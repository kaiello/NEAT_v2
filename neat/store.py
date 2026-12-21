"""Immutable object versions and conditional publication state for R01 and R04."""
from base64 import b64encode
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

MAX_BYTES = 3 * 1024 * 1024
_MAX_STATE = 384 * 1024  # Leave space for DynamoDB key and attribute overhead.


def _key(key: str) -> None:
    if (not isinstance(key, str) or not key.isprintable() or len(key.encode()) > 1024
            or "\\" in key or any(part in {"", ".", ".."} for part in key.split("/"))):
        raise ValueError("invalid object key")


def validate_ref(ref: dict) -> None:
    if not isinstance(ref, dict) or set(ref) != {"key", "version", "sha256"}:
        raise ValueError("invalid object reference")
    _key(ref["key"])
    version = ref["version"]
    if (not isinstance(version, str) or not re.fullmatch(r"[!-~]{1,1024}", version)
            or version.lower() == "null"):
        raise ValueError("missing or invalid version")
    digest = ref["sha256"]
    if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("invalid object digest")


def _check_size(raw: bytes) -> None:
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("invalid or oversized object")


def _verified(ref: dict, raw: bytes) -> bytes:
    _check_size(raw)
    if sha256(raw).hexdigest() != ref["sha256"]:
        raise ValueError("object digest mismatch")
    return raw


def _encode(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":"))


def _change(pk: str, expected: int, value: dict) -> str:
    if (type(expected) is not int or not 0 <= expected < 2**63 - 1
            or not isinstance(value, dict) or type(value.get("generation")) is not int
            or value["generation"] != expected + 1):
        raise ValueError("invalid generation change")
    text = _encode(value)
    if not isinstance(pk, str) or not pk or len(pk.encode()) > 2048 or len(text.encode()) > _MAX_STATE:
        raise ValueError("invalid state key or size")
    return text


def _decode(generation: str, text: str) -> dict:
    value = json.loads(text)
    if (not isinstance(value, dict) or type(value.get("generation")) is not int
            or not 1 <= value["generation"] < 2**63 or str(value["generation"]) != generation
            or _encode(value) != text):
        raise ValueError("inconsistent state record")
    return value


class LocalStore:
    """One on-disk SQLite file. Object keys are data, never filesystem paths."""

    def __init__(self, root: str | Path):
        folder = Path(root)
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = folder / "neat.sqlite3"
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS objects (
                name TEXT, version TEXT, body BLOB NOT NULL, PRIMARY KEY (name, version))""")
            db.execute("""CREATE TABLE IF NOT EXISTS state (
                pk TEXT PRIMARY KEY, generation INTEGER NOT NULL, payload TEXT NOT NULL)""")

    def put(self, key: str, raw: bytes) -> dict:
        _key(key)
        _check_size(raw)
        version = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO objects VALUES (?, ?, ?)", (key, version, raw))
        return {"key": key, "version": version, "sha256": sha256(raw).hexdigest()}

    def get(self, ref: dict) -> bytes:
        validate_ref(ref)
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT body FROM objects WHERE name=? AND version=? AND length(body)<=?",
                             (ref["key"], ref["version"], MAX_BYTES)).fetchone()
        if row is None:
            raise ValueError("missing or oversized version")
        return _verified(ref, row[0])

    def read(self, pk: str) -> dict | None:
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT generation, payload FROM state WHERE pk=?", (pk,)).fetchone()
        return None if row is None else _decode(str(row[0]), row[1])

    def cas(self, pk: str, expected: int, value: dict) -> bool:
        text = _change(pk, expected, value)
        if expected and pk.startswith("BUILD#"):
            return False
        # Compare and write in one SQL statement, even across processes.
        with closing(sqlite3.connect(self.path)) as db, db:
            if expected == 0:
                result = db.execute("INSERT INTO state VALUES (?, 1, ?) ON CONFLICT(pk) DO NOTHING",
                                    (pk, text))
            else:
                result = db.execute("UPDATE state SET generation=?, payload=? WHERE pk=? AND generation=?",
                                    (expected + 1, text, pk, expected))
            return result.rowcount == 1


def _error(exc: Exception) -> str | None:
    response = getattr(exc, "response", None)
    error = response.get("Error") if isinstance(response, dict) else None
    return error.get("Code") if isinstance(error, dict) else None


class AWSStore:
    """Low-level S3 and DynamoDB calls. Construct SDK clients only on first use."""

    def __init__(self, bucket: str, table: str, *, s3=None, ddb=None):
        self.bucket, self.table = bucket, table
        self._clients = {"s3": s3, "dynamodb": ddb}

    def _client(self, name: str):
        if self._clients[name] is None:
            import boto3
            self._clients[name] = boto3.client(name)
        return self._clients[name]

    def put(self, key: str, raw: bytes) -> dict:
        _key(key)
        _check_size(raw)
        digest = sha256(raw)
        response = self._client("s3").put_object(
            Bucket=self.bucket, Key=key, Body=raw,
            ChecksumSHA256=b64encode(digest.digest()).decode("ascii"))
        ref = {"key": key, "version": response.get("VersionId"), "sha256": digest.hexdigest()}
        validate_ref(ref)
        return ref

    def get(self, ref: dict) -> bytes:
        validate_ref(ref)
        try:
            response = self._client("s3").get_object(
                Bucket=self.bucket, Key=ref["key"], VersionId=ref["version"])
        except Exception as exc:
            if _error(exc) in {"NoSuchVersion", "NoSuchKey", "NotFound", "404"}:
                raise ValueError("missing object version") from exc
            raise
        with closing(response["Body"]) as body:
            size = response.get("ContentLength")
            if (response.get("VersionId") != ref["version"]
                    or type(size) is not int or not 0 <= size <= MAX_BYTES):
                raise ValueError("wrong object version or size")
            raw = body.read(MAX_BYTES + 1)
            if len(raw) != size:
                raise ValueError("object length mismatch")
        return _verified(ref, raw)

    def read(self, pk: str) -> dict | None:
        response = self._client("dynamodb").get_item(
            TableName=self.table, Key={"pk": {"S": pk}}, ConsistentRead=True)
        if "Item" not in response:
            return None
        item = response["Item"]
        if item.get("pk") != {"S": pk}:
            raise ValueError("unexpected state key")
        return _decode(item["generation"]["N"], item["payload"]["S"])

    def cas(self, pk: str, expected: int, value: dict) -> bool:
        text = _change(pk, expected, value)
        if expected and pk.startswith("BUILD#"):
            return False
        item = {"pk": {"S": pk}, "generation": {"N": str(expected + 1)}, "payload": {"S": text}}
        condition = {"ConditionExpression": "attribute_not_exists(pk)"}
        if expected:
            condition = {"ConditionExpression": "#gen = :expected",
                         "ExpressionAttributeNames": {"#gen": "generation"},
                         "ExpressionAttributeValues": {":expected": {"N": str(expected)}}}
        try:
            self._client("dynamodb").put_item(TableName=self.table, Item=item, **condition)
        except Exception as exc:
            if _error(exc) == "ConditionalCheckFailedException":
                return False
            raise
        return True
