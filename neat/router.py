"""Developer-only routing probe. A proposal confers no evidence or authority."""
from contextlib import closing
from datetime import UTC, datetime
from http.client import HTTPException, HTTPSConnection
import json
from os import getenv
import re


_MODEL = "deepseek-flash"
_QUESTIONS = ("What is pull angle?", "What is toe temper?")
_INSTRUCTION = (
    'Return JSON only: {"intent":"lookup","term":"..."} with the complete '
    'literal subject of the question in lowercase, or {"intent":"abstain","term":""}. '
    'Do not answer the question or add fields.'
)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def parse_proposal(question: str, raw: str) -> dict[str, str]:
    """Validate an untrusted JSON proposal locally, independent of transport."""
    if (type(question) is not str or not 1 <= len(question) <= 512
            or type(raw) is not str or len(raw) > 1024):
        raise ValueError("invalid input")
    try:
        obj = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise ValueError("invalid JSON") from None
    if not isinstance(obj, dict) or obj.keys() != {"intent", "term"}:
        raise ValueError("invalid fields")
    intent, term = obj["intent"], obj["term"]
    if intent == "abstain" and term == "":
        return obj
    text = " ".join(question.lower().split())
    if (intent != "lookup" or not isinstance(term, str) or len(term) > 80
            or not re.fullmatch(r"[a-z0-9]+(?:[ -][a-z0-9]+)*(?:\([a-z0-9]+\))?", term)
            or not re.search(r"(?<![\w(-])" + re.escape(term) + r"(?![\w()-])", text)):
        raise ValueError("invalid literal term")
    return obj


def _fallback(reason: str) -> dict[str, str]:
    return {"status": "fallback", "model": _MODEL, "reason": reason}


def _validate(question: str, body: bytes) -> dict[str, str]:
    if len(body) > 16384:
        return _fallback("oversize")
    try:
        reply = json.loads(body.decode("utf-8"), object_pairs_hook=_unique)
        model = reply["model"]
        if (not isinstance(model, str) or not model.isascii()
                or model.lower() not in {_MODEL, "deepseek-v4.1-flash-1214"}):
            return _fallback("unsupported_model")
        created = reply["created"]
        choice, = reply["choices"]
        if (type(created) is not int or choice["finish_reason"] != "stop"
                or choice["message"]["role"] != "assistant"):
            return _fallback("invalid_response")
        date = datetime.fromtimestamp(created, UTC).date().isoformat()
        proposal = parse_proposal(question, choice["message"]["content"])
        # The synthetic probe additionally requires the entire question subject.
        if proposal["intent"] == "lookup" and f"What is {proposal['term']}?" != question:
            return _fallback("partial_term")
        return dict(status="validated", model=model, date=date, **proposal)
    except (KeyError, TypeError, ValueError, OverflowError, OSError, RecursionError):
        return _fallback("invalid_response")


def route(question: str, *, live: bool = False) -> dict[str, str]:
    """Opt in to at most one synthetic POST. No redirects, proxy or retries."""
    if live is not True:
        return {"status": "disabled", "model": _MODEL}
    if type(question) is not str or question not in _QUESTIONS:
        return _fallback("question_blocked")
    key = getenv("DEEPSEEK_API_KEY")
    if not key or not re.fullmatch(r"[!-~]{1,512}", key):
        return _fallback("missing_key")
    body = json.dumps({
        "model": _MODEL, "temperature": 0, "max_tokens": 96,
        "thinking": {"type": "disabled"}, "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": _INSTRUCTION},
                     {"role": "user", "content": question}],
    })
    try:
        with closing(HTTPSConnection("api.deepseek.com", timeout=15)) as conn:
            conn.request("POST", "/chat/completions", body=body,
                         headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
            reply = conn.getresponse()
            if reply.status != 200:
                return _fallback(f"http_{reply.status}")
            return _validate(question, reply.read(16385))
    except TimeoutError:
        return _fallback("timeout")
    except (OSError, HTTPException, ValueError):
        return _fallback("transport")
