"""R01/R04. Real SQLite and local, injected AWS protocol doubles only."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import Mock

from neat.store import AWSStore, LocalStore, MAX_BYTES

KEY = "sources/alpha/guide.pdf"
HEAD = "HEAD#alpha"
BUILD = "BUILD#alpha#" + "a" * 64
RAW = b"first edition"
REF = {"key": KEY, "version": "v1", "sha256": sha256(RAW).hexdigest()}


class LocalVersions(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        self.store = LocalStore(self.root)

    def test_exact_immutable_version_and_digest(self):
        a = self.store.put(KEY, RAW)
        b = self.store.put(KEY, b"second edition")
        self.assertNotEqual(a["version"], b["version"])
        self.assertEqual(LocalStore(self.root).get(a), RAW)
        self.assertEqual(self.store.get(b), b"second edition")
        for ref in (dict(a, version="missing"), dict(a, key="sources/alpha/other.pdf"),
                    dict(a, sha256=b["sha256"])):
            with self.assertRaises(ValueError):
                self.store.get(ref)

    def test_byte_budget(self):
        self.assertEqual(MAX_BYTES, 3 * 1024 * 1024)
        raw = bytes(MAX_BYTES)
        self.assertEqual(self.store.get(self.store.put(KEY, raw)), raw)
        with self.assertRaises(ValueError):
            self.store.put(KEY, raw + b"x")

    def test_state_conflicts_and_immutable_completion(self):
        self.assertIsNone(self.store.read(HEAD))
        first = {"generation": 1, "readers": ["r"]}
        second = {"generation": 2, "readers": []}
        self.assertFalse(self.store.cas(HEAD, 1, second))
        self.assertTrue(self.store.cas(BUILD, 0, first))
        self.assertFalse(self.store.cas(BUILD, 0, first))
        self.assertFalse(self.store.cas(BUILD, 1, second))
        self.assertTrue(self.store.cas(HEAD, 0, first))
        self.assertTrue(self.store.cas(HEAD, 1, second))
        self.assertFalse(self.store.cas(HEAD, 1, dict(second, readers=["r"])))
        self.assertEqual(self.store.read(BUILD), first)
        self.assertEqual(self.store.read(HEAD), second)

    def test_concurrent_writers_have_one_winner(self):
        for expected in (0, 1):
            barrier = Barrier(2)

            def publish(who):
                value = {"generation": expected + 1, "owner": who}
                barrier.wait(timeout=10)
                return self.store.cas(HEAD, expected, value)

            with ThreadPoolExecutor(2) as pool:
                wins = list(pool.map(publish, ["blue", "green"]))
            self.assertEqual(sum(wins), 1)
            self.assertEqual(self.store.read(HEAD)["owner"], "blue" if wins[0] else "green")


class ServiceError(Exception):
    def __init__(self, code):
        self.response = {"Error": {"Code": code}}


class InjectedAWS(unittest.TestCase):
    def setUp(self):
        self.s3 = Mock()
        self.ddb = Mock()
        self.store = AWSStore("bucket", "table", s3=self.s3, ddb=self.ddb)

    def test_strict_pins_and_sizes_before_io(self):
        for ref in (None, {}, dict(REF, etag="x"), dict(REF, version=None),
                    dict(REF, version=""), dict(REF, version="null"),
                    dict(REF, key="../guide.pdf"), dict(REF, sha256="z"*64),
                    dict(REF, sha256=REF["sha256"].upper())):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                self.store.get(ref)
        with self.assertRaises(ValueError):
            self.store.put(KEY, bytes(MAX_BYTES + 1))
        self.assertEqual(self.s3.mock_calls, [])

    def test_no_generation_jumps_or_implicit_overwrite(self):
        for gen, new in ((0, True), (False, 1), (1, 1), (1, 3), (-1, 0), (0, 1.0)):
            with self.assertRaises(ValueError):
                self.store.cas(HEAD, gen, {"generation": new})
        self.assertFalse(self.store.cas(BUILD, 1, {"generation": 2}))
        self.assertEqual(self.ddb.mock_calls, [])

    def test_put_requires_returned_version(self):
        for response in ({}, {"VersionId": "null"}):
            self.s3.put_object.return_value = response
            with self.assertRaises(ValueError):
                self.store.put(KEY, RAW)
        self.s3.put_object.return_value = {"VersionId": "v1"}
        self.assertEqual(self.store.put(KEY, RAW), REF)
        args = self.s3.put_object.call_args.kwargs
        self.assertEqual((args["Bucket"], args["Key"], args["Body"]), ("bucket", KEY, RAW))

    def test_exact_s3_read_and_no_latest_retry(self):
        self.s3.get_object.return_value = dict(VersionId="v1", Body=BytesIO(RAW), ContentLength=len(RAW))
        self.assertEqual(self.store.get(REF), RAW)
        self.s3.get_object.assert_called_once_with(Bucket="bucket", Key=KEY, VersionId="v1")
        self.s3.get_object.side_effect = ServiceError("NoSuchVersion")
        with self.assertRaises(ValueError):
            self.store.get(REF)
        self.assertEqual(self.s3.get_object.call_count, 2)
        self.s3.get_object.side_effect = ServiceError("AccessDenied")
        with self.assertRaises(ServiceError):
            self.store.get(REF)

    def test_wrong_version_truncation_and_hash_fail_closed(self):
        for version, data, length in (
            ("other", RAW, len(RAW)), (None, RAW, len(RAW)), ("v1", RAW, 1),
            ("v1", RAW, MAX_BYTES + 1), ("v1", b"other", 5),
            ("v1", bytes(MAX_BYTES + 1), len(RAW)),
        ):
            handle = BytesIO(data)
            self.s3.get_object.return_value = dict(VersionId=version, Body=handle, ContentLength=length)
            with self.assertRaises(ValueError):
                self.store.get(REF)
            self.assertTrue(handle.closed)

    def test_strong_reads_and_only_conditional_conflicts_are_retries(self):
        self.ddb.get_item.return_value = {}
        self.assertIsNone(self.store.read(HEAD))
        self.ddb.get_item.assert_called_once_with(
            TableName="table", Key={"pk": {"S": HEAD}}, ConsistentRead=True)
        first = {"generation": 1, "build": "spring"}
        self.assertTrue(self.store.cas(HEAD, 0, first))
        args = self.ddb.put_item.call_args.kwargs
        self.assertIn("attribute_not_exists", args["ConditionExpression"])
        self.assertEqual(args["Item"]["pk"], {"S": HEAD})
        self.ddb.get_item.return_value = {"Item": args["Item"]}
        self.assertEqual(self.store.read(HEAD), first)
        self.ddb.get_item.return_value = {"Item": {**args["Item"], "pk": {"S": "HEAD#other"}}}
        with self.assertRaises(ValueError):
            self.store.read(HEAD)
        self.ddb.put_item.side_effect = ServiceError("ConditionalCheckFailedException")
        self.assertFalse(self.store.cas(HEAD, 1, {"generation": 2}))
        update = self.ddb.put_item.call_args.kwargs
        self.assertIn("=", update["ConditionExpression"])
        self.assertIn({"N": "1"}, update["ExpressionAttributeValues"].values())
        self.ddb.put_item.side_effect = ServiceError("AccessDenied")
        with self.assertRaises(ServiceError):
            self.store.cas(HEAD, 1, {"generation": 2})
