"""R66. Disposable graph check after an independent, complete layout review."""
from hashlib import sha256

from neat import core
from neat.connection import local_graph
from neat.core import require
from .preview import preview, review


def rehearse(inputs: list[tuple[bytes, dict, str]]) -> dict:
    """The caller supplies only the two full, previously scored originals."""
    require(len(inputs) == 2)
    plans = []
    for raw, manifest, pin in inputs:
        require(sha256(raw).hexdigest() == manifest["sha256"] == manifest["version"])
        item, = manifest["assets"]
        require(item["kind"] == "figure" and not item["continued"] and len(manifest["pages"]) == 1)
        approved = review(manifest, pin, [item["id"]])
        part = core.identify("assets8a-evidence", pin, item["id"], item["page"])
        asset = dict(id=item["id"], key=item["name"], kind=item["kind"],
                     parts=[dict(id=part, page=item["page"])])
        index = dict(scope=manifest["scope"], edition=manifest["edition"], build=pin, assets=[asset])
        plans.append((index, core.identify("assets8a-rehearsal", pin), approved))
    first, second = [m for _, m, _ in inputs]
    require(first["sha256"] != second["sha256"] and first["edition"] != second["edition"]
            and first["scope"] == second["scope"] and first["document"] == second["document"]
            and first["assets"][0]["name"] == second["assets"][0]["name"])
    with local_graph() as graph:
        for index, ticket, _ in plans:
            graph.prepare(index, ticket, ["observer"])
            graph.prepare(index, ticket, ["observer"])
        for i, (index, ticket, approved) in enumerate(plans):
            raw, manifest, pin = inputs[i]
            other, other_ticket, _ = plans[1-i]
            asset, = index["assets"]
            args = dict(scope=index["scope"], build=pin, edition=index["edition"],
                        ticket=ticket, subject="observer", key=asset["key"])
            expected = [dict(id=asset["id"], via="DIRECT", evidence=[asset["parts"][0]["id"]])]
            require(graph.resolve(**args) == expected)
            for change in (dict(scope="other-"+index["scope"]), dict(edition=other["edition"]),
                           dict(ticket=other_ticket), dict(subject="outsider")):
                require(graph.resolve(**(args | change)) == [])
            view = preview(raw, manifest, pin, asset["id"], approved)
            require(view.mode == "region" and view.page == asset["parts"][0]["page"]
                    and view.asset_id == asset["id"] and sha256(view.png).hexdigest() == view.sha256)
            require(graph.resolve(**args) == expected)
    return dict(projected=len(plans), replayed=len(plans), denied=4*len(plans), reopened=len(plans))
