"""R53. Offline checks against synthetic, adversarial selector replies."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from http.client import HTTPException
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "tools"), *sys.path]):
    import selector6d


QUESTION = "Which page has the green banner?"
IDS = ["abcde1234567890" + str(i) for i in range(4)]
ROWS = [{"id": key, "passage": f"Banner sample {i}"} for i, key in enumerate(IDS)]
USAGE = dict(prompt_tokens=90, completion_tokens=26, total_tokens=116,
             prompt_cache_hit_tokens=32, prompt_cache_miss_tokens=58)


def envelope(content: str = '{"mode":"abstain","ids":[]}') -> dict:
    return dict(model="deepseek-flash", object="chat.completion", created=1735689600,
                choices=[dict(index=0, finish_reason="stop", logprobs=None,
                              message=dict(role="assistant", content=content))],
                usage=USAGE.copy())


def encoded(obj: dict) -> bytes:
    return json.dumps(obj).encode()


class SyntheticSelector(unittest.TestCase):
    def setUp(self):
        self.ledger = Path(self.enterContext(tempfile.TemporaryDirectory())) / "attempts"
        self.enterContext(patch("socket.create_connection", side_effect=AssertionError("network")))
        self.https = self.enterContext(patch.object(selector6d, "HTTPSConnection"))
        self.conn = self.https.return_value
        self.reply = self.conn.getresponse.return_value
        self.reply.status = 200
        self.reply.headers = Message()
        self.reply.headers["Content-Type"] = "application/json; charset=utf-8"
        self.reply.headers["Transfer-Encoding"] = "chunked"
        self.reply.read.return_value = encoded(envelope())

    def choose(self, question=QUESTION, rows=ROWS, token="synthetic"):
        return selector6d.select(question, rows, self.ledger, token)

    def check_invalid(self, result, code):
        self.assertEqual(result, dict(mode="invalid", ids=[], error=code,
                                      prompt_tokens=result["prompt_tokens"],
                                      completion_tokens=result["completion_tokens"],
                                      cached_tokens=result["cached_tokens"]))
        for field in ("prompt_tokens", "completion_tokens", "cached_tokens"):
            self.assertIs(type(result[field]), int)
            self.assertGreaterEqual(result[field], 0)

    def test_fixed_request_one_response_and_no_diagnostic_content(self):
        self.assertEqual(self.choose(), dict(mode="abstain", ids=[], error=None,
                                             prompt_tokens=90, completion_tokens=26, cached_tokens=32))
        self.https.assert_called_once_with("api.deepseek.com", timeout=15)
        self.conn.request.assert_called_once()
        args, kwargs = self.conn.request.call_args
        self.assertEqual(args, ("POST", "/chat/completions"))
        self.assertEqual(kwargs["headers"], {"Authorization": "Bearer synthetic",
                                             "Content-Type": "application/json"})
        body = json.loads(kwargs["body"])
        system, user = body.pop("messages")
        self.assertEqual(system["role"], "system")
        self.assertIn("JSON", system["content"])
        self.assertEqual(user["role"], "user")
        self.assertEqual(json.loads(user["content"]), {"question": QUESTION, "candidates": ROWS})
        self.assertEqual(body, dict(model="deepseek-flash", temperature=0, max_tokens=128,
                                    thinking={"type": "disabled"}, stream=False,
                                    response_format={"type": "json_object"}))
        self.reply.read.assert_called_once_with(16385)
        self.conn.close.assert_called_once()
        for path in self.ledger.rglob("*"):
            raw = path.name.encode() + (path.read_bytes() if path.is_file() else b"")
            for secret in ("synthetic", QUESTION, IDS[0], ROWS[0]["passage"]):
                self.assertNotIn(secret.encode(), raw)

    def test_only_explicit_ordered_decisions(self):
        for i, (mode, ids) in enumerate((("support", IDS[:1]), ("support", IDS[2::-1]),
                                         ("ambiguous", IDS[1:3]), ("ambiguous", IDS[:3]),
                                         ("abstain", []))):
            obj = envelope(json.dumps(dict(mode=mode, ids=ids)))
            obj["model"] = "DeepSeek-V4.1-Flash-1214"
            obj["usage"]["prompt_tokens_details"] = {"cached_tokens": 32}
            obj["usage"]["completion_tokens_details"] = {"reasoning_tokens": 0}
            self.reply.read.return_value = encoded(obj)
            self.assertEqual(self.choose(f"Sample {i}"), dict(mode=mode, ids=ids, error=None,
                                                               prompt_tokens=90, completion_tokens=26,
                                                               cached_tokens=32))

    def test_bad_input_stops_before_reservation_or_transport(self):
        bad = [[], None, ROWS * 2, [None], [dict(ROWS[0], grant=True)], [{"id": IDS[0]}],
               [{"id": f"{i:016x}", "passage": "entry"} for i in range(17)]]
        bad.extend([dict(ROWS[0], id=key)] for key in (IDS[0].upper(), "x", 3, IDS[0] + " "))
        bad.extend([dict(ROWS[0], passage=value)] for value in
                   (" ", 1, "x" * 641, "x\x00", "https://example.invalid", "\ud800"))
        for rows in bad:
            self.check_invalid(self.choose(rows=rows), "input")
        for value in ("", None, "\t", "x" * 513, "http://example.invalid", "\ud800"):
            self.check_invalid(self.choose(question=value), "input")
        for token in ("", None, 1, "a\nb", "x" * 513):
            self.check_invalid(self.choose(token=token), "input")
        self.https.assert_not_called()
        self.assertFalse(self.ledger.exists())
        largest = [dict(id=f"{i:016x}", passage="x" * 640) for i in range(16)]
        self.assertEqual(self.choose("q" * 512, largest)["mode"], "abstain")

    def test_malformed_or_unbound_decisions_never_release_ids(self):
        invalid = ["", "null", "[]", "no", "{}", '{"mode":"abstain","ids":[]} extra',
                   '{"mode":"abstain","mode":"abstain","ids":[]}',
                   '{"mode":"abstain","ids":[],"i\\u0064s":[]}',
                   '{"mode":"abstain","ids":[],"tool":null}',
                   '{"mode":"abstain","ids":[],"url":"https://example.invalid"}',
                   '{"mode":"abstain","ids":[],"answer":"green"}',
                   '{"mode":"abstain","ids":[],"query":"MATCH"}',
                   '{"mode":"abstain","ids":[]}' + " " * 1024]
        invalid.extend(json.dumps(dict(mode=mode, ids=ids)) for mode, ids in (
            ("support", []), ("support", IDS), ("support", IDS[0]), ("support", [None]),
            ("support", ["0" * 16]), ("support", [IDS[0], IDS[0]]), ("support", [{}]),
            ("support", [IDS[0], "https://example.invalid"]), ("ambiguous", IDS[:1]),
            ("ambiguous", IDS), ("abstain", IDS[:1]), ("abstain", None), ("support", [True]),
            ("invalid", []), ([], []), ("Support", IDS[:1])))
        for i, content in enumerate(invalid):
            with self.subTest(n=i):
                self.reply.read.return_value = encoded(envelope(content))
                result = self.choose(f"Test {i}")
                self.check_invalid(result, "proposal")
                self.assertEqual(result["completion_tokens"], 26)
        self.assertEqual(self.conn.request.call_count, len(invalid))

    def test_reject_ambiguous_envelopes_and_trailing_data(self):
        obj = envelope()
        choice, = obj["choices"]
        raw = encoded(obj)
        bad = [b"\xff", b"{", b"[]", b"null", raw + raw, raw + b" " * 16384,
               b'{"model":"deepseek-flash",' + raw[1:],
               raw.replace(b'"role":', b'"role":"user","role":'),
               encoded(dict(obj, choices=[])), encoded(dict(obj, choices=[choice, choice])),
               encoded(dict(obj, model="other")), encoded(dict(obj, created=True)),
               encoded(dict(obj, error={"message": "untrusted"})), encoded(dict(obj, extra="data"))]
        bad.extend(encoded(dict(obj, choices=[dict(choice, **change)])) for change in
                   (dict(finish_reason="length"), dict(index=False), dict(tool_calls=[])))
        for change in (dict(role="user"), dict(content=[]), dict(tool_calls=[]),
                       dict(function_call=None), dict(reasoning_content="leak"), dict(url="file://x")):
            item = dict(choice, message=dict(choice["message"], **change))
            bad.append(encoded(dict(obj, choices=[item])))
        for i, payload in enumerate(bad):
            with self.subTest(n=i):
                self.reply.read.return_value = payload
                self.check_invalid(self.choose(f"Test {i}"), "envelope")

    def test_usage_rejects_unreliable_costs(self):
        bad = [None, {}, dict(USAGE, prompt_tokens=True), dict(USAGE, completion_tokens=-1),
               dict(USAGE, total_tokens=116.0), dict(USAGE, total_tokens=115),
               dict(USAGE, completion_tokens=129, total_tokens=219),
               dict(USAGE, prompt_cache_hit_tokens=91), dict(USAGE, prompt_cache_miss_tokens=False),
               dict(USAGE, prompt_tokens_details={"cached_tokens": 5}),
               dict(USAGE, completion_tokens_details={"reasoning_tokens": 1})]
        for i, usage in enumerate(bad):
            with self.subTest(n=i):
                self.reply.read.return_value = encoded(dict(envelope(), usage=usage))
                self.check_invalid(self.choose(f"Test {i}"), "envelope")

    def test_invalid_http_framing(self):
        for i, headers in enumerate((
                [], [("Content-Length", "3")], [("Content-Length", "1"), ("Content-Length", "2")],
                [("Content-Length", "123"), ("Transfer-Encoding", "chunked")],
                [("Content-Encoding", "gzip")], [("Content-Type", "text/html")])):
            with self.subTest(n=i):
                self.reply.headers = Message()
                self.reply.headers["Content-Type"] = "application/json"
                for key, value in headers:
                    self.reply.headers[key] = value
                self.check_invalid(self.choose(f"Test {i}"), "envelope")

    def test_bounded_empty_provider_metadata_and_explicit_length(self):
        del self.reply.headers["Transfer-Encoding"]
        for i, logprobs in enumerate((None, [], {}, {"content": [], "reasoning_content": None,
                                                     "refusal": []})):
            obj = dict(envelope(), id="test-response")
            choice = obj["choices"][0]
            choice["logprobs"] = logprobs
            choice["message"].update(tool_calls=[], reasoning_content="", refusal=None,
                                     server_tool_calls=None, annotations=[])
            raw = encoded(obj)
            self.reply.read.return_value = raw
            del self.reply.headers["Content-Length"]
            self.reply.headers["Content-Length"] = str(len(raw))
            self.assertEqual(self.choose(f"Test {i}")["mode"], "abstain")

    def test_reject_populated_or_unknown_provider_metadata(self):
        for i, field in enumerate(("tool_calls", "server_tool_calls", "reasoning_content",
                                   "refusal", "annotations", "extra")):
            obj = dict(envelope(), id="test-response")
            obj["choices"][0]["message"][field] = ["x"]
            self.reply.read.return_value = encoded(obj)
            self.check_invalid(self.choose(f"Message {i}"), "envelope")
        for i, item in enumerate((False, [1], {"content": ["x"]}, {"other": []}, {"refusal": ""})):
            obj = dict(envelope(), id="test-response")
            obj["choices"][0]["logprobs"] = item
            self.reply.read.return_value = encoded(obj)
            self.check_invalid(self.choose(f"Choice {i}"), "envelope")

    def test_http_redirect_and_rate_limit_never_follow_or_read(self):
        for i, status in enumerate((301, 307, 401, 429, 503)):
            self.reply.status = status
            self.check_invalid(self.choose(f"Test {i}"), "http")
        self.reply.read.assert_not_called()
        self.assertEqual(self.conn.request.call_count, 5)
        self.assertEqual(self.conn.close.call_count, 5)

    def test_exceptions_do_not_log_or_recover_the_attempt(self):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            for i, (ex, code) in enumerate(((TimeoutError, "timeout"), (OSError, "transport"),
                                            (HTTPException, "transport"))):
                self.conn.request.side_effect = ex("synthetic")
                self.check_invalid(self.choose(f"Test {i}"), code)
                self.check_invalid(self.choose(f"test   {i}", ROWS[::-1]), "repeat")
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(self.conn.request.call_count, 3)
        self.assertEqual(self.conn.close.call_count, 3)

    def test_ledger_failure_blocks_transport(self):
        self.ledger.write_bytes(b"busy")
        self.check_invalid(self.choose(), "ledger")
        self.https.assert_not_called()

    def test_incomplete_or_noncontiguous_ledger_blocks_transport(self):
        for name, marker in (("01", b""), ("01", b"a" * 33), ("02", b"a" * 32)):
            with self.subTest(slot=name, size=len(marker)):
                (self.ledger.parent / f"{name}-{len(marker)}").mkdir()
                self.ledger = self.ledger.parent / f"{name}-{len(marker)}"
                (self.ledger / name).write_bytes(marker)
                self.check_invalid(self.choose(), "ledger")
        self.https.assert_not_called()

    def test_unconfirmed_disk_write_prevents_request_and_blocks_retry(self):
        with patch("os.fsync", side_effect=OSError("disk error")):
            self.check_invalid(self.choose(), "ledger")
        self.check_invalid(self.choose(), "repeat")
        self.https.assert_not_called()

    def test_fresh_interpreter_cannot_reuse_interrupted_attempt(self):
        self.conn.request.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.choose()
        code = """
from unittest.mock import patch
from pathlib import Path
import sys
sys.path.insert(0, str(Path('tools').resolve()))
import selector6d
with patch('selector6d.HTTPSConnection') as transport:
    result = selector6d.select('Which page has the green banner?',
                               [dict(id='f' * 16, passage='Changed')],
                               Path(sys.argv[1]), 'synthetic')
    transport.assert_not_called()
    raise SystemExit(0 if result['error'] == 'repeat' else 1)
"""
        check = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(self.ledger)],
                               cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=30)
        self.assertEqual(check.returncode, 0)
        self.assertEqual((check.stdout, check.stderr), (b"", b""))

    def test_question_race_allows_at_most_one_request(self):
        with ThreadPoolExecutor(max_workers=6) as executor:
            outcomes = list(executor.map(lambda _: self.choose(), range(12)))
        self.assertEqual(sum(item["mode"] == "abstain" for item in outcomes), 1)
        self.conn.request.assert_called_once()

    def test_no_more_than_36_attempts_including_provider_failure(self):
        self.reply.status = 502
        for i in range(36):
            self.check_invalid(self.choose(f"Test {i}"), "http")
        self.ledger = self.ledger.resolve()
        self.reply.status = 200
        self.check_invalid(self.choose("One more"), "limit")
        self.assertEqual(self.conn.request.call_count, 36)
