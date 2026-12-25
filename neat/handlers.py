"""Lambda entry points. Tests inject adapters via Python only, never event fields."""
from base64 import b64decode, b64encode
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
from functools import lru_cache
import re

from . import core, query
from .connection import remote_graph
from .store import AWSStore


@dataclass(frozen=True)
class Runtime:
    store: object
    scope: str
    graph: object = None
    issuer: str = ""
    audience: str = ""
    follow: bool = True
    ranker: object = None
    proposal: object = None
    expand: bool = True
    previous: bool = False  # Evaluation injection only, never accepted from a request.
    selector: str = "v3"
    test_selector: Callable | None = None  # Python-only local evaluation, never an event field.
    reviewer: str = ""  # Trusted offline configuration only.
    semantic_revision: int | None = None
    indexed: object = None  # Trusted local adapter. Never chosen by a request.


@lru_cache(maxsize=1)
def _scorer(folder):
    from .rank import scorer
    return scorer(folder)


def _default_ranker():
    value = os.getenv("NEAT_MODEL_DIR")
    return _scorer(Path(value).resolve()) if value else None


@contextmanager
def _runtime(injected, needs_graph=True, *, ranker=None):
    if injected is not None:
        yield injected
        return
    store = AWSStore(os.environ["NEAT_BUCKET"], os.environ["NEAT_TABLE"])
    scope = os.environ["NEAT_SCOPE"]
    if needs_graph:
        with remote_graph() as graph:
            yield Runtime(store, scope, graph, os.getenv("NEAT_ISSUER"), os.getenv("NEAT_AUDIENCE"),
                          ranker=ranker)
    else:
        yield Runtime(store, scope)


def ingest(event, context, *, runtime=None):
    with _runtime(runtime, False) as rt:
        return core.ingest(rt.store, rt.scope, event)


def index(event, context, *, runtime=None):
    with _runtime(runtime) as rt:
        return core.publish(rt.store, rt.scope, rt.graph, event)


def _subject(event, rt):
    claims = event["requestContext"]["authorizer"]["claims"]
    issuer = rt.issuer if rt is not None else os.getenv("NEAT_ISSUER")
    audience = rt.audience if rt is not None else os.getenv("NEAT_AUDIENCE")
    core.require(issuer and audience and claims["iss"] == issuer
                 and claims["aud"] == audience and claims["token_use"] == "id"
                 and core.matches(r"[a-zA-Z0-9-]{1,96}", claims["sub"]))
    return claims["sub"]


def _json(code, status):
    return dict(statusCode=code, body=json.dumps(status if isinstance(status, dict)
                                               else {"status": status}),
                headers={"Content-Type": "application/json", "Cache-Control": "private, no-store"})


def _body(event):
    value = event["body"]
    core.require(isinstance(value, str) and len(value) <= 4096)
    raw = b64decode(value, validate=True) if event.get("isBase64Encoded") else value.encode()
    body = core.decode(raw)
    core.require(isinstance(body, dict) and body.keys() <= {"question", "edition", "generation"})
    q = body["question"]
    core.require(isinstance(q, str) and q.strip() and q.isprintable() and len(q) <= 240)
    if "generation" in body:
        core.require(type(body["generation"]) is int and 0 < body["generation"] < 2**63)
    if "edition" in body:
        core.require(core.matches(core.SLUG, body["edition"]))
    return body


_BAD = (KeyError, ValueError, TypeError, RecursionError)


def search(event, context, *, runtime=None):
    try:
        subject = _subject(event, runtime)
        try:
            body = _body(event)
        except _BAD:
            return _json(400, "invalid")
        # Only Search needs local weights. Keep model pin failures distinct
        # from invalid identities, and leave the ZIP's lexical path intact.
        try:
            ranker = _default_ranker() if runtime is None else None
        except Exception:
            return _json(503, "unavailable")
        with _runtime(runtime, ranker=ranker) as rt:
            if rt.indexed is not None:
                core.require(rt.indexed.current(subject)["scope"] == rt.scope)
                return _json(200, rt.indexed.lookup(subject, body))
            return _json(200, query.lookup(rt, subject, body))
    except _BAD:
        return _json(404, "withheld")
    except Exception:
        return _json(503, "unavailable")


def _range(event, size):
    simple = [v for k, v in (event.get("headers") or {}).items() if k.lower() == "range"]
    multi = [v for k, vals in (event.get("multiValueHeaders") or {}).items()
             if k.lower() == "range" for v in vals]
    if not (simple or multi):
        return None
    core.require(not (simple and multi) or simple == multi)
    vals = multi or simple
    core.require(len(vals) == 1)
    match = core.matches(r"bytes=([0-9]{0,12})-([0-9]{0,12})", vals[0])
    core.require(match and any(match.groups()))
    if match[1]:
        start = int(match[1])
        end = min(size - 1, int(match[2])) if match[2] else size - 1
    else:
        start, end = max(0, size - int(match[2])), size - 1
    core.require(0 <= start <= end < size)
    return start, end


def source(event, context, *, runtime=None):
    try:
        with _runtime(runtime) as rt:
            subject = _subject(event, rt)
            path = event["pathParameters"]
            params = event["queryStringParameters"]
            core.require(isinstance(path, dict) and isinstance(params, dict))
            eid = path["evidence"]
            multi = event.get("multiValueQueryStringParameters")
            core.require(multi is None or isinstance(multi, dict))
            core.require(not multi or multi == {k: [v] for k, v in params.items()})
            if rt.indexed is not None:
                core.require(rt.indexed.current(subject)["scope"] == rt.scope)
                raw, head = rt.indexed.reopen(subject, eid, params)
            else:
                raw, head = query.reopen(rt, subject, eid, params)
            size = len(raw)
            headers = {"Cache-Control": "private, no-store", "Content-Type": "application/pdf",
                       "Accept-Ranges": "bytes", "X-Content-Type-Options": "nosniff",
                       "Referrer-Policy": "no-referrer"}
            try:
                span = _range(event, size)
            except _BAD:
                headers["Content-Range"] = f"bytes */{size}"
                return dict(statusCode=416, headers=headers, body="")
            if span:
                start, end = span
                headers["Content-Range"] = f"bytes {start}-{end}/{size}"
                raw = raw[start:end + 1]
            headers["Content-Length"] = str(len(raw))
            data = b64encode(raw).decode("ascii")
            active = (rt.indexed.current(subject) if rt.indexed is not None
                      else query.current(rt, subject, source=True))
            core.require(active == head)
            return dict(statusCode=206 if span else 200, body=data, isBase64Encoded=True,
                        headers=headers)
    except _BAD:
        return _json(404, "withheld")
    except Exception:
        return _json(503, "unavailable")
