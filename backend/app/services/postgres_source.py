"""Operator-pinned PostgreSQL connections. No client hostnames, SQL or connection strings."""
from contextlib import contextmanager
from ipaddress import ip_address
import re
import psycopg
from psycopg import sql
from cryptography.fernet import Fernet
from app.core.config import settings


def endpoints(workspace_id):
    return {alias: cfg for alias, cfg in settings.postgres_sources.items()
            if cfg.get("workspace") == workspace_id or (
                settings.environment == "development" and cfg.get("workspace") == "local-demo")}


def credentials():
    if not settings.connector_key:
        raise ValueError("Connector key missing.")
    return Fernet(settings.connector_key.get_secret_value().encode())


@contextmanager
def reader(source):
    cfg = endpoints(source.workspace_id)[source.endpoint]
    address = ip_address(cfg["address"])
    local = settings.environment == "development" and address.is_loopback
    if address.is_link_local or address.is_unspecified or address.is_multicast:
        raise ValueError("Invalid source address")
    if not all(re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}", cfg[k]) for k in ("database", "user", "host", "schema")):
        raise ValueError("Invalid source configuration")
    password = credentials().decrypt(source.credential.encode()).decode()
    with psycopg.connect(host=cfg["host"], hostaddr=str(address), port=int(cfg.get("port", 5432)),
                         dbname=cfg["database"], user=cfg["user"], password=password,
                         sslmode="disable" if local else "verify-full", sslrootcert=cfg.get("ca"),
                         connect_timeout=5, application_name="datadoctor_reader",
                         options="-c default_transaction_read_only=on -c statement_timeout=10000 "
                                 "-c lock_timeout=1500 -c idle_in_transaction_session_timeout=15000 "
                                 "-c search_path=pg_catalog") as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        unsafe = conn.execute("""SELECT rolsuper OR rolcreaterole OR rolcreatedb OR rolbypassrls
            OR rolreplication FROM pg_roles WHERE rolname = current_user""").fetchone()
        if not unsafe or unsafe[0]:
            raise ValueError("A restricted read-only role is required.")
        yield conn, cfg["schema"]


def discover(conn, namespace):
    rows = conn.execute("""
        SELECT c.relname, c.reltuples::bigint, a.attname, t.typname, a.attnotnull,
               has_table_privilege(c.oid,'INSERT,UPDATE,DELETE,TRUNCATE,TRIGGER,REFERENCES')
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_attribute a ON a.attrelid=c.oid JOIN pg_type t ON t.oid=a.atttypid
        WHERE n.nspname=%s AND c.relkind='r' AND a.attnum>0 AND NOT a.attisdropped
          AND has_table_privilege(c.oid,'SELECT')
        ORDER BY c.relname,a.attnum LIMIT 2001
    """, (namespace,)).fetchall()
    if len(rows) > 2000:
        raise ValueError("Source schema is too wide.")
    tables = {}
    for table, estimate, name, dtype, required, writable in rows:
        if writable:
            raise ValueError("Writable table access is not permitted.")
        entry = tables.setdefault(table, {"estimate": estimate if estimate >= 0 else None, "columns": {}})
        entry["columns"][name] = {"type": dtype, "nullable": not required}
    return tables


def visible(source, conn, schema):
    excluded = endpoints(source.workspace_id)[source.endpoint].get("exclude", [])
    tables = discover(conn, schema)
    for entry in tables.values():
        entry["columns"] = {k: v for k, v in entry["columns"].items() if k not in excluded}
    return {t: v for t, v in tables.items() if v["columns"]}


def catalog(source):
    with reader(source) as (conn, schema):
        return visible(source, conn, schema)


def snapshot(source, monitor):
    from app.services.observations import summarize
    with reader(source) as (conn, schema):
        columns = visible(source, conn, schema)[monitor.relation]["columns"]
        if len(columns) > 80:
            raise ValueError("Scan column limit exceeded.")
        allowed = {"int2", "int4", "int8", "numeric", "float4", "float8", "bool",
                   "text", "varchar", "bpchar", "date", "timestamp", "timestamptz", "uuid"}
        selected = [name for name, spec in columns.items() if spec["type"] in allowed]
        if not selected:
            raise ValueError("No supported columns.")
        table = sql.Identifier(schema, monitor.relation)
        config = endpoints(source.workspace_id)[source.endpoint].get("windows", {}).get(monitor.relation)
        window = None
        subset, sort, args = sql.SQL(""), sql.SQL(""), ()
        if config:
            key = config["column"]
            dtype = columns[key]["type"]
            field = sql.Identifier(key)
            sort = sql.SQL(" ORDER BY {}").format(field)
            if config["kind"] == "rolling_hours" and dtype == "timestamptz" and 1 <= config["hours"] <= 8760:
                subset = sql.SQL(" WHERE {} >= now() - make_interval(hours => %s) AND {} < now()").format(field, field)
                args = (int(config["hours"]),)
                window = dict(kind="rolling_hours", hours=args[0], column=key)
            elif config["kind"] == "incremental" and dtype in {"int2","int4","int8"} and not columns[key]["nullable"]:
                # Only a single-column primary key supports a strict watermark.
                primary = conn.execute("""SELECT a.attname FROM pg_index i
                    JOIN pg_attribute a ON i.indrelid=a.attrelid AND i.indkey[0]=a.attnum
                    JOIN pg_class c ON i.indrelid=c.oid JOIN pg_namespace n ON c.relnamespace=n.oid
                    WHERE i.indisprimary AND i.indnkeyatts=1 AND n.nspname=%s AND c.relname=%s""",
                    (schema, monitor.relation)).fetchone()
                if primary != (key,):
                    raise ValueError("Incremental scans require a single integer primary key.")
                previous = getattr(monitor, "previous_window", {})
                lower = previous.get("through") if previous.get("column") == key else None
                if lower is not None:
                    subset, args = sql.SQL(" WHERE {} > %s").format(field), (lower,)
                window = dict(kind="incremental", column=key, through=lower)
            else:
                raise ValueError("Invalid window.")
        count = conn.execute(sql.SQL("SELECT count(*) FROM ONLY {}{}").format(table, subset), args).fetchone()[0]
        fields = sql.SQL(", ").join(sql.SQL("left({}::text, 256)").format(sql.Identifier(c)) for c in selected)
        rows = conn.execute(sql.SQL("SELECT {} FROM ONLY {}{}{} LIMIT %s").format(fields, table, subset, sort),
                            (*args, monitor.row_limit)).fetchall()
        if window and window["kind"] == "incremental" and rows:
            window["through"] = int(rows[-1][selected.index(key)])
    result = summarize(columns, selected, rows, count, monitor.rules)
    result["window"] = window
    return result
