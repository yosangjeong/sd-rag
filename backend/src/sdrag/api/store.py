"""Records kept per user: conversations and uploaded documents.

In AWS they are kept in DynamoDB, in one table. The partition key is the user, so a
query can only ever read one user's items. This keeps users apart through the key
itself, not through a filter that someone could forget to add. For local runs and
tests, a dict in memory is used instead. Both classes follow the Store interface.

Each item has pk = "USER#<user id>" and one of these sort keys (sk):
- sk = "CONV#<id>": a conversation. It holds the title, ts (when it started) and
  updated (when it last changed).
- sk = "MSG#<conversation id>#<time>#<random>": one message, {role, text, ts}, and for
  an answer its citations, mode and the page's chips. Each message is its own item, so
  a long conversation stays under DynamoDB's 400 KB item limit (one growing list did
  not). A query by the prefix "MSG#<conversation id>#" reads them in order.
- sk = "DOC#<id>": an uploaded document. It holds the file name, the status (queued,
  processing, retrying, done or failed), the chunk count, timings and any error.
"""

import json
import threading
import time
import uuid
from decimal import Decimal
from typing import Protocol

import boto3


class Store(Protocol):
    """The methods both stores have (MemoryStore and DynamoStore)."""

    def add_message(self, user: str, conv_id: str | None, message: dict) -> str: ...
    def conversations(self, user: str) -> list[dict]: ...
    def conversation(self, user: str, conv_id: str) -> dict | None: ...
    def put_document(self, user: str, doc: dict) -> None: ...
    def update_document(self, user: str, doc_id: str, **fields) -> None: ...
    def documents(self, user: str) -> list[dict]: ...


def new_id() -> str:
    """A new random id: 16 hex characters."""
    return uuid.uuid4().hex[:16]


_last = [0]  # the last value _order() returned (a list, so the function can change it)
_lock = threading.Lock()


def _order() -> int:
    """Nanoseconds since 1970, always larger than the last value this process returned.
    This way messages sort in the order they were written, even when two are written
    within the same clock tick."""
    with _lock:
        # the clock, or one more than the last value when the clock has not moved on
        _last[0] = max(time.time_ns(), _last[0] + 1)
        return _last[0]


class MemoryStore:
    """Keeps the records in a dict in memory: for local runs and tests."""

    def __init__(self) -> None:
        self.items: dict[tuple[str, str], dict] = {}

    def add_message(self, user, conv_id, message):
        conv_id = conv_id or new_id()
        key = (user, f"CONV#{conv_id}")
        now = time.time()
        if key not in self.items:  # a new conversation, titled by its first message
            self.items[key] = {
                "id": conv_id,
                "title": message["text"][:60],
                "messages": [],
                "ts": now,
            }
        item = self.items[key]
        item["messages"].append(message)
        item["updated"] = now  # as in DynamoStore: the list is sorted by this
        return conv_id

    def conversations(self, user):
        found = []
        for (u, k), v in self.items.items():
            if u == user and k.startswith("CONV#"):
                found.append(
                    {"id": v["id"], "title": v["title"], "ts": v["ts"], "updated": v["updated"]}
                )
        return found

    def conversation(self, user, conv_id):
        return self.items.get((user, f"CONV#{conv_id}"))

    def put_document(self, user, doc):
        self.items[(user, f"DOC#{doc['id']}")] = dict(doc)

    def update_document(self, user, doc_id, **fields):
        self.items[(user, f"DOC#{doc_id}")].update(fields)

    def documents(self, user):
        found = []
        for (u, k), v in self.items.items():
            if u == user and k.startswith("DOC#"):
                found.append(v)
        return found


def _ddb(value):
    """DynamoDB does not accept floats, so numbers are turned into Decimal. This is done
    by writing the value to JSON and reading it back."""
    return json.loads(json.dumps(value, default=str), parse_float=Decimal)


def _no_keys(item: dict) -> dict:
    """The item without its table keys pk and sk."""
    out = {}
    for k, v in item.items():
        if k not in ("pk", "sk"):
            out[k] = v
    return out


class DynamoStore:
    """Keeps the records in a DynamoDB table (in AWS)."""

    def __init__(self, table: str, region: str) -> None:
        self.table = boto3.resource("dynamodb", region_name=region).Table(table)

    @staticmethod
    def _pk(user: str) -> str:
        return f"USER#{user}"

    def add_message(self, user, conv_id, message):
        new = not conv_id  # no id given: start a new conversation (as MemoryStore does)
        conv_id = conv_id or new_id()
        key = {"pk": self._pk(user), "sk": f"CONV#{conv_id}"}
        now = int(time.time())
        if new:
            item = dict(key)
            item.update({"id": conv_id, "title": message["text"][:60], "ts": now, "updated": now})
            self.table.put_item(Item=item)
        else:
            self.table.update_item(
                Key=key,
                UpdateExpression="SET updated = :t",
                ExpressionAttributeValues={":t": now},
                # the conversation must exist under this user: another user's id fails here
                ConditionExpression="attribute_exists(pk)",
            )
        # the message's sort key: conversation, a 20-digit time (sorts in order), 4 random
        sk = f"MSG#{conv_id}#{_order():020d}#{new_id()[:4]}"
        item = {"pk": self._pk(user), "sk": sk}
        item.update(_ddb(message))
        self.table.put_item(Item=item)
        return conv_id

    def _query(self, user: str, prefix: str, fields: tuple[str, ...] = ()) -> list[dict]:
        """Every item of the user whose sort key starts with `prefix`. A query returns at
        most 1 MB, so the items are read page by page. If `fields` is given, only these
        attributes are read (the conversation list does not need the messages)."""
        from boto3.dynamodb.conditions import Key

        # this user's items whose sort key starts with `prefix`
        condition = Key("pk").eq(self._pk(user)) & Key("sk").begins_with(prefix)
        args = {"KeyConditionExpression": condition}
        if fields:
            # The names go through placeholders, because some of them are DynamoDB
            # reserved words.
            # The expression lists "#f0, #f1, ...", and each "#fN" maps to a real name.
            args["ProjectionExpression"] = ", ".join(f"#f{i}" for i in range(len(fields)))
            names = {}
            for i, f in enumerate(fields):
                names[f"#f{i}"] = f
            args["ExpressionAttributeNames"] = names
        items = []
        start = {}  # where the next page starts (empty: the first page)
        while True:
            r = self.table.query(**args, **start)
            # The keys hold the user's Cognito id. It is never sent back to the browser
            # (only its hash is shown), so the keys are removed here.
            for i in r["Items"]:
                items.append(_no_keys(i))
            if "LastEvaluatedKey" not in r:
                return items
            start = {"ExclusiveStartKey": r["LastEvaluatedKey"]}

    def conversations(self, user):
        found = []
        for i in self._query(user, "CONV#", ("id", "title", "ts", "updated")):
            updated = i.get("updated", i["ts"])  # an old item has no "updated": its start
            found.append({"id": i["id"], "title": i["title"], "ts": i["ts"], "updated": updated})
        return found

    def conversation(self, user, conv_id):
        r = self.table.get_item(Key={"pk": self._pk(user), "sk": f"CONV#{conv_id}"})
        item = r.get("Item")
        if not item:
            return None
        msgs = self._query(user, f"MSG#{conv_id}#")
        # Items written before 2026-11-16 kept their messages inside the conversation
        # item, so those come first, then the message items.
        result = _no_keys(item)
        result["messages"] = list(item.get("messages", [])) + msgs
        return result

    def put_document(self, user, doc):
        item = {"pk": self._pk(user), "sk": f"DOC#{doc['id']}"}
        item.update(_ddb(doc))
        self.table.put_item(Item=item)

    def update_document(self, user, doc_id, **fields):
        # This builds an update like "SET #status = :status, #error = :error".
        # "#status" stands for the field name "status", and ":status" for its new value.
        # Placeholders are needed because some names are DynamoDB reserved words.
        names = {}
        for k in fields:
            names[f"#{k}"] = k
        values = {}
        for k, v in _ddb(fields).items():
            values[f":{k}"] = v
        assignments = ", ".join(f"#{k} = :{k}" for k in fields)
        self.table.update_item(
            Key={"pk": self._pk(user), "sk": f"DOC#{doc_id}"},
            UpdateExpression="SET " + assignments,
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
        )

    def documents(self, user):
        return self._query(user, "DOC#")
