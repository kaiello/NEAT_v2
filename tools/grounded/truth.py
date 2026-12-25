"""Public print order and exact qualified/v2 truth. No Search or projection dependency."""
from hashlib import sha256

from neat import core
from .pack import ASSETS, LINKS

BUILD = "c0c6108a39cb4cd8e9004f04fa5e4793be44df80e3fd1d8ae5833a18f899558c"
PDF = "5bbcc1bdb293392f3a8326139a2fd46b7a63b736a0995d8001918976b2a50792"
CAPTIONS = {
    14: "76104da829b2a49a1df0086e82230088810f6494f900df4b68779e7cfdbdbc73",
    15: "3dc79c4c969232d7ae4adfffc74444ff7cf088bf7c409b7a111c17f4f905e8d5",
    16: "d39a41b94189aa7b54fafa7e042e0d8c697214af79fa77a5686bf1a850c06e01",
    17: "d8dbce64bcf9a547569352e5a44a7113063cbd3941b9f07b383363a7ee140f28",
    18: "7140ce63ff082b0f02673cc55ec21d4030683ba6be3b010ee4903be7a5d3b3af",
    19: "2f705832f8a575e84f4c6d27a483dc33e1d22772e8cf99cc9dcc794e268fe9f8",
}
KIND = {k: kind for k, kind, _ in ASSETS}
PRINT = [(k, q) for k, _, quotes in ASSETS for q in quotes]


def _asset(key: str) -> str:
    return core.identify("asset", BUILD, "games", key, KIND[key])


def _rows(key: str) -> list[dict]:
    result = []
    for n, (owner, quote) in enumerate(PRINT, 1):
        if owner != key:
            continue
        role = "continuation" if n == 17 else "caption" if n in CAPTIONS else "passage"
        anchor = dict(page=n, label=f"D-{n}", line=2, quote=quote, method="native", occurrence=CAPTIONS.get(n))
        eid = core.identify("qualified-segment", _asset(key), dict(anchor, role=role, region=None))
        link = f"/pilot/v1/source/{eid}?edition=r1&generation=1&build={BUILD}&document=games&page={n}#page={n}"
        result.append(dict(anchor, link=link, asset=key, asset_id=_asset(key), kind=KIND[key], id=eid,
                           index=n-1, document="games", quote_sha256=sha256(quote.encode()).hexdigest(),
                           part_role=role, role="support"))
    return result


def expected(status: str, keys: tuple[str, ...]) -> dict:
    if status in ("blocked", "abstained"):
        return dict(status="abstained")
    if status == "ambiguous":
        return dict(status=status, clarification=True,
                    prompt="Please specify the full identifier or qualified name.",
                    options=[dict(id=_asset(k), kind=KIND[k]) for k in keys])
    redirect = len(keys) == 2 and (*keys, "redirect") in LINKS
    hits, evidence = [], []
    for i, key in enumerate(keys):
        rows = _rows(key)
        evidence.extend(rows)
        if not (i and redirect):
            hits.append(dict(seed=key, basis="hybrid", relevance="lookup", path=[]))
        hits[-1]["path"].append(dict(id=_asset(key), via="REDIRECT" if i and redirect else "DIRECT",
                                     evidence=[r["id"] for r in rows]))
    route = dict(path=hits[0]["path"]) if status == "verified" else dict(hits=hits)
    return dict(route, status=status, candidates=[h["seed"] for h in hits], evidence=evidence, scope="test",
                edition="r1", generation=1, build=BUILD, view="original_page_only",
                sources=dict(games=dict(version="v1", sha256=PDF)))
