"""R65. Offline OpenMetadata File projection of a verified document version."""
from collections.abc import Callable
from hashlib import sha256
from typing import Literal, TypedDict
from uuid import UUID

from neat import core


type Permitted = Callable[[str], bool]


class Team(TypedDict):
    type: Literal["team"]
    id: str


class Lineage(TypedDict):
    neatScope: str
    neatEdition: str
    neatDocument: str
    neatProfile: str
    neatManifestSha256: str


class FileRequest(TypedDict):
    name: str
    service: Literal["neat-local"]
    fileType: Literal["PDF"]
    checksum: str
    fileVersion: str
    owners: list[Team]
    extension: Lineage


def project(manifest: dict, owner: str, permitted: Permitted) -> FileRequest | None:
    """Hash the complete private manifest but export only approved envelope fields."""
    core.require(type(manifest) is dict and core.matches(core.SLUG, manifest.get("scope")))
    scope = manifest["scope"]
    if permitted(scope) is not True:
        return None
    core.require(manifest.get("scope") == scope and manifest.get("schema") == "assets8a/v1")
    core.require(all(core.matches(core.SLUG, manifest.get(k)) for k in ("edition", "document", "profile")))
    core.require(all(type(manifest.get(k)) is list for k in ("pages", "assets", "relations")))
    core.require(core.matches(core.ID, manifest.get("sha256")))
    version = manifest.get("version")
    core.require(core.matches(r"[a-zA-Z0-9][a-zA-Z0-9._+-]{0,127}", version)
                 and version.lower() not in ("null", "latest"))
    core.require(type(owner) is str and len(owner) == 36)
    team = UUID(owner)
    core.require(team.int != 0 and str(team) == owner)

    edition, document = manifest["edition"], manifest["document"]
    identity = core.identify("assets8a/openmetadata/file/v1", scope, edition, document, version)
    record = FileRequest(
        name="doc-" + identity, service="neat-local", fileType="PDF",
        checksum=manifest["sha256"], fileVersion=version, owners=[Team(type="team", id=owner)],
        extension=Lineage(neatScope=scope, neatEdition=edition, neatDocument=document,
                          neatProfile=manifest["profile"],
                          neatManifestSha256=sha256(core.canonical(manifest)).hexdigest()))
    return record if permitted(scope) is True else None


class FakeCatalog:
    """Single-process, create-once transport. Keep only detached catalog bytes."""

    def __init__(self):
        self._rows: dict[tuple[str, str], bytes] = {}

    @property
    def writes(self) -> int:
        return len(self._rows)

    def upsert(self, manifest: dict, owner: str, permitted: Permitted) -> FileRequest | None:
        record = project(manifest, owner, permitted)
        if record is None:
            return None
        scope = record["extension"]["neatScope"]
        raw = core.canonical(record)
        if permitted(scope) is not True:
            return None
        # A conflicting retry cannot overwrite an earlier document-version pin.
        core.require(self._rows.setdefault((scope, record["name"]), raw) == raw)
        return record

    def get(self, scope: str, name: str, permitted: Permitted) -> FileRequest | None:
        core.require(core.matches(core.SLUG, scope))
        if permitted(scope) is not True:
            return None
        raw = self._rows.get((scope, name))
        record = core.decode(raw) if raw is not None else None
        return record if permitted(scope) is True else None
