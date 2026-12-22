"""Read only configured flat fields. No user queries, expressions or URIs."""
from ipaddress import ip_address
import re
from pymongo import MongoClient
from app.core.config import settings
from app.services.postgres_source import credentials
from app.services.observations import summarize


def read(source, monitor=None):
    cfg = settings.mongo_sources[source.endpoint]
    ip = ip_address(cfg["address"])
    if ip.is_link_local or ip.is_unspecified or ip.is_multicast:
        raise ValueError("Invalid address.")
    local = ip.is_loopback and settings.environment == "development"
    tls = {"tls": False} if local else {"tls": True, "tlsCAFile":cfg["ca"]}
    dbname = cfg["database"]
    with MongoClient(host=str(ip), port=int(cfg.get("port", 27017)), directConnection=True, retryReads=False,
            username=cfg["user"], password=credentials().decrypt(source.credential.encode()).decode(),
            authSource=dbname, serverSelectionTimeoutMS=5000, timeoutMS=12000, **tls) as client:
        db = client[dbname]
        roles = db.command("connectionStatus")["authInfo"]["authenticatedUserRoles"]
        if roles != [{"role":"read","db":dbname}]:
            raise ValueError("Use a dedicated read role for the approved database.")
        tables = {}
        if len(cfg["collections"]) > 25:
            raise ValueError("Too many collections.")
        for name, fields in cfg["collections"].items():
            if monitor and monitor.relation != name:
                continue
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,120}", name):
                raise ValueError("Unsupported collection name.")
            if not 1 <= len(fields) <= 80 or any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,99}", f) for f in fields):
                raise ValueError("Configure up to 80 simple fields.")
            if not db.list_collection_names(filter={"name":name, "type":"collection"}):
                continue
            collection = db[name]
            projection = {f:{"kind":{"$type":"$"+f},"value":{"$substrCP":[{"$convert":{
                "input":"$"+f, "to":"string", "onError":"", "onNull":""}},0,256]}} for f in fields}
            rows = list(collection.aggregate([{"$limit": monitor.row_limit if monitor else 30},
                {"$project":{"_id":0, **projection}}], maxTimeMS=10000, allowDiskUse=False))
            schema = {}
            for field in fields:
                kinds = {r[field]["kind"] for r in rows} - {"null", "missing"}
                if kinds - {"int","long","decimal","double","date","string","bool","objectId"}:
                    raise ValueError("Only flat scalar fields are supported.")
                numeric = kinds and kinds <= {"int","long","decimal","double"}
                schema[field] = {"type":"numeric" if numeric else "text", "nullable":True, "observed_types":sorted(kinds)}
            if monitor:
                values = [tuple(None if r[c]["kind"] in {"missing","null"} else r[c]["value"] for c in fields) for r in rows]
                return summarize(schema, fields, values, collection.count_documents({}, maxTimeMS=10000), monitor.rules)
            tables[name] = {"columns":schema, "estimate":None}
        if monitor:
            raise ValueError("Collection unavailable.")
        return tables
