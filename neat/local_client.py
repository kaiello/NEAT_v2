"""Local REST proxy event adapter. These are synthetic test identities only."""
import json
from urllib.parse import parse_qs, urlsplit

from . import handlers


def request(who):
    claims = dict(sub=who, iss="local", aud="local", token_use="id")
    return {"requestContext": {"authorizer": {"claims": claims}}}


def ask(rt, question, who="reader", **pins):
    event = dict(request(who), httpMethod="POST", body=json.dumps(dict(question=question, **pins)))
    return json.loads(handlers.search(event, None, runtime=rt)["body"])


def open_source(rt, link, value=None, who="reader"):
    url = urlsplit(link)
    if not url.path.startswith("/pilot/v1/source/") or url.netloc or url.scheme:
        raise ValueError("unexpected source route")
    params = parse_qs(url.query, keep_blank_values=True)
    event = dict(request(who), httpMethod="GET",
                 pathParameters={"evidence": url.path.split("/")[-1]},
                 queryStringParameters={k: v[0] for k, v in params.items()},
                 multiValueQueryStringParameters=params,
                 headers={"Range": value} if value is not None else {})
    return handlers.source(event, None, runtime=rt)
