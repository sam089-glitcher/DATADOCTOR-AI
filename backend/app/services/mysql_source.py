"""Restricted MySQL 8 reader. Recheck effective grants before every snapshot."""
from contextlib import contextmanager
from ipaddress import ip_address
import re
import pymysql

from app.core.config import settings
from app.services.postgres_source import credentials
from app.services.observations import summarize

TYPES = {"int":"int4", "tinyint":"int2", "smallint":"int2", "mediumint":"int4", "bigint":"int8",
         "float":"float4", "double":"float8", "decimal":"numeric", "text":"text", "varchar":"varchar",
         "char":"bpchar", "date":"date", "datetime":"timestamp", "timestamp":"timestamp"}


@contextmanager
def connect(source):
    cfg = settings.mysql_sources[source.endpoint]
    ip = ip_address(cfg["address"])
    if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
        raise ValueError("Invalid source address.")
    local = settings.environment == "development" and ip.is_loopback
    tls = {} if local else dict(ssl_ca=cfg["ca"], ssl_verify_cert=True, ssl_verify_identity=True)
    with pymysql.connect(host=str(ip), port=int(cfg.get("port", 3306)), user=cfg["user"],
            password=credentials().decrypt(source.credential.encode()).decode(), database=cfg["database"],
            connect_timeout=5, read_timeout=12, write_timeout=5, local_infile=False, **tls) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SHOW GRANTS")
            grants = [r[0] for r in cursor.fetchall()]
            # Reject roles, additional privileges and grant options, even for unrelated schemas.
            if not grants or any(not re.fullmatch(r"GRANT (USAGE|SELECT) ON .+ TO `[^`]+`@`[^`]+`", g) for g in grants):
                raise ValueError("Use a dedicated reader with SELECT only.")
            cursor.execute("SET SESSION MAX_EXECUTION_TIME = 10000")
            cursor.execute("SET SESSION lock_wait_timeout = 2")
            cursor.execute("START TRANSACTION READ ONLY")
            yield cursor


def discover(cursor, excluded):
    cursor.execute("""SELECT c.TABLE_NAME, c.COLUMN_NAME, c.DATA_TYPE, c.IS_NULLABLE, t.TABLE_ROWS
        FROM information_schema.COLUMNS c JOIN information_schema.TABLES t
        ON c.TABLE_SCHEMA=t.TABLE_SCHEMA AND c.TABLE_NAME=t.TABLE_NAME
        WHERE c.TABLE_SCHEMA=DATABASE() AND t.TABLE_TYPE='BASE TABLE'
        ORDER BY c.TABLE_NAME, c.ORDINAL_POSITION LIMIT 2001""")
    rows = cursor.fetchall()
    if len(rows) > 2000:
        raise ValueError("Schema limit exceeded.")
    tables = {}
    for table, name, dtype, nullable, estimate in rows:
        if name not in excluded:
            item = tables.setdefault(table, {"estimate":estimate, "columns":{}})
            item["columns"][name] = {"type":TYPES.get(dtype, "unsupported"), "nullable":nullable == "YES"}
    return tables


def quote(name):
    return "`" + name.replace("`", "``").replace("%", "%%") + "`"


def read(source, monitor=None):
    with connect(source) as cur:
        tables = discover(cur, settings.mysql_sources[source.endpoint].get("exclude", []))
        if monitor is None:
            return tables
        schema = tables[monitor.relation]["columns"]
        fields = [c for c in schema if schema[c]["type"] != "unsupported"]
        if not fields or len(schema) > 80:
            raise ValueError("Unsupported column set.")
        table = quote(monitor.relation)
        cur.execute(f"SELECT COUNT(*) FROM {table}", ())
        count = cur.fetchone()[0]
        cols = ", ".join(f"LEFT(CAST({quote(c)} AS CHAR), 256)" for c in fields)
        cur.execute(f"SELECT {cols} FROM {table} LIMIT %s", (monitor.row_limit,))
        return summarize(schema, fields, cur.fetchall(), count, monitor.rules)
