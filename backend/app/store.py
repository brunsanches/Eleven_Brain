import json
import os
import time
from decimal import Decimal

TABLE = os.environ.get("TABLE_NAME")
LOCAL_FILE = os.path.join(os.path.dirname(__file__), "..", ".local_store.json")

_table = None


def _tbl():
    global _table
    if _table is None:
        import boto3
        _table = boto3.resource("dynamodb").Table(TABLE)
    return _table


def _local_load():
    if os.path.exists(LOCAL_FILE):
        with open(LOCAL_FILE) as f:
            return json.load(f)
    return {}


def _local_save(data):
    with open(LOCAL_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False)


def put(pk, value):
    payload = json.dumps(value, ensure_ascii=False)
    if TABLE:
        _tbl().put_item(Item={"pk": pk, "data": payload, "ts": Decimal(str(time.time()))})
    else:
        d = _local_load()
        d[pk] = {"data": payload, "ts": time.time()}
        _local_save(d)


def get(pk):
    if TABLE:
        item = _tbl().get_item(Key={"pk": pk}).get("Item")
        return json.loads(item["data"]) if item else None
    item = _local_load().get(pk)
    return json.loads(item["data"]) if item else None


def delete(pk):
    if TABLE:
        _tbl().delete_item(Key={"pk": pk})
    else:
        d = _local_load()
        d.pop(pk, None)
        _local_save(d)


def list_prefix(prefix):
    if TABLE:
        items, kwargs = [], {}
        while True:
            r = _tbl().scan(**kwargs)
            items += [i for i in r["Items"] if i["pk"].startswith(prefix)]
            if "LastEvaluatedKey" not in r:
                break
            kwargs["ExclusiveStartKey"] = r["LastEvaluatedKey"]
        items.sort(key=lambda i: float(i["ts"]), reverse=True)
        return [json.loads(i["data"]) for i in items]
    d = _local_load()
    rows = [(v["ts"], json.loads(v["data"])) for k, v in d.items() if k.startswith(prefix)]
    rows.sort(key=lambda r: r[0], reverse=True)
    return [r[1] for r in rows]
