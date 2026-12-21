"""R05-R07. Offline proposal validation and the synthetic-only request gate."""
import json
import unittest
from unittest.mock import patch

from neat import router


PULL = "What is pull angle?"
TOE = "What is toe temper?"


def proposal(term, intent="lookup"):
    return json.dumps(dict(term=term, intent=intent))


def envelope(content, **changes):
    message = {"role": "assistant", "content": content}
    reply = {"model": "DeepSeek-V4.1-Flash-1214", "created": 1735689600,
             "choices": [{"finish_reason": "stop", "message": message}]}
    return json.dumps({**reply, **changes}).encode()


class Proposal(unittest.TestCase):
    def test_generic_literal_term_and_explicit_abstention(self):
        self.assertEqual(router.parse_proposal("Find the Silk   Sail.", proposal("silk sail")),
                         {"intent": "lookup", "term": "silk sail"})
        self.assertEqual(router.parse_proposal("Show C12(K)", proposal("c12(k)"))["term"], "c12(k)")
        self.assertEqual(router.parse_proposal(TOE, proposal("", "abstain")),
                         {"intent": "abstain", "term": ""})

    def test_rejects_nonliteral_partial_tokens_extra_duplicate_or_malformed_fields(self):
        for raw in (proposal("drag angle"), proposal("pull ang"), proposal("pull\nangle"),
                    proposal(""), proposal(None), proposal("pull angle", "abstain"),
                    proposal("pull angle", "answer"), "[]", "invalid", "x" * 1025,
                    '{"intent":"lookup","term":"pull angle","answer":"text"}',
                    '{"intent":"lookup","term":"x","term":"pull angle"}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                router.parse_proposal(PULL, raw)


class SyntheticGate(unittest.TestCase):
    def setUp(self):
        self.env = self.enterContext(patch.object(router, "getenv", return_value="synthetic"))
        self.https = self.enterContext(patch.object(router, "HTTPSConnection"))
        self.conn = self.https.return_value
        self.reply = self.conn.getresponse.return_value
        self.reply.status = 200

    def test_off_by_default_and_never_send_other_input(self):
        self.assertEqual(router.route(PULL)["status"], "disabled")
        self.assertEqual(router.route(TOE, live="true")["status"], "disabled")
        for question in (PULL + "\n", TOE.lower(), "A different question", None, []):
            self.assertEqual(router.route(question, live=True)["reason"], "question_blocked")
        self.env.assert_not_called()
        self.https.assert_not_called()

    def test_missing_configuration_makes_no_request(self):
        self.env.return_value = None
        self.assertEqual(router.route(PULL, live=True)["reason"], "missing_key")
        self.https.assert_not_called()

    def test_one_fixed_request_and_sanitized_result(self):
        self.reply.read.return_value = envelope(proposal("pull angle"), id="discard", usage={})
        self.assertEqual(router.route(PULL, live=True),
                         dict(status="validated", intent="lookup", term="pull angle",
                              model="DeepSeek-V4.1-Flash-1214", date="2025-01-01"))
        self.env.assert_called_once_with("DEEPSEEK_API_KEY")
        self.https.assert_called_once_with("api.deepseek.com", timeout=15)
        self.conn.request.assert_called_once()
        args, kwargs = self.conn.request.call_args
        self.assertEqual(args, ("POST", "/chat/completions"))
        request = json.loads(kwargs["body"])
        self.assertEqual(request.pop("messages")[-1], {"role": "user", "content": PULL})
        self.assertEqual(request, dict(model="deepseek-flash", temperature=0, max_tokens=96,
                                       thinking={"type": "disabled"}, response_format={"type": "json_object"}))
        self.conn.close.assert_called_once()

    def test_model_can_only_propose_a_lookup_or_abstention(self):
        self.reply.read.return_value = envelope(proposal("", "abstain"), model="deepseek-flash")
        result = router.route(TOE, live=True)
        self.assertEqual((result["status"], result["intent"], result["term"]), ("validated", "abstain", ""))

    def test_bad_model_envelope_or_term_never_becomes_a_lookup(self):
        for body in (b"broken", b"x" * 16385, envelope(proposal("toe temper"), created=True),
                     envelope(proposal("toe temper"), model="deepseek-v4-flash"),
                     envelope(proposal("toe temper"), model="unapproved"),
                     envelope(proposal("toe temper"), choices=[]),
                     envelope(proposal("temper")), envelope(proposal("other term"))):
            self.reply.read.return_value = body
            result = router.route(TOE, live=True)
            self.assertEqual(result["status"], "fallback")
            self.assertEqual(set(result), {"status", "model", "reason"})

    def test_no_redirect_no_error_content_no_retry(self):
        self.reply.status = 307
        self.assertEqual(router.route(TOE, live=True)["reason"], "http_307")
        self.reply.read.assert_not_called()
        self.conn.request.assert_called_once()
        self.conn.request.reset_mock()
        self.conn.request.side_effect = TimeoutError("private details")
        self.assertEqual(router.route(TOE, live=True),
                         dict(status="fallback", reason="timeout", model="deepseek-flash"))
        self.conn.request.assert_called_once()
