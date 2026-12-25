"""R01/R02. Explicit, local-only PDF admission. No conversion or credentials."""
from contextlib import closing, contextmanager
from hashlib import sha256
from io import BytesIO
import re

from neat import core
from neat.core import require
from tools.assets8a import portable
from . import local_linear

MAX_PADDING = 1024
_TAIL = re.compile(rb"startxref[ \t]*(?:\r\n?|\n)([0-9]{1,9})[ \t]*(?:\r\n?|\n)"
                   rb"%%EOF(?:\r\n?|\n)?([\x00\t\n\f\r ]*)")
_XSTREAM = re.compile(rb"[1-9][0-9]{0,8}\s+[0-9]{1,5}\s+obj\b")


def _structure(data: bytes) -> tuple[int, local_linear.Layout | None]:
    require(re.match(rb"%PDF-(?:1\.[0-7]|2\.0)[\r\n]", data) and data.find(b"%PDF-", 1) < 0)
    pos = data.rfind(b"startxref", max(0, len(data)-MAX_PADDING-64))
    require(pos > 0 and data[pos-1] in b"\r\n")
    tail = _TAIL.fullmatch(data, pos)
    require(tail and len(tail[2]) <= MAX_PADDING)
    offset = int(tail[1])
    require(0 < offset < pos)
    linear = local_linear.inspect(data, offset, pos, len(tail[2]))
    # Only the specifically validated linearized pair may cross an interior EOF.
    require(linear is not None or data.rfind(b"%%EOF", 0, pos) < offset)
    ending = data[max(0, pos-128):pos].rstrip(b"\t\n\f\r ")
    require((data.startswith(b"xref", offset) and data[offset+4] in b"\t\n\r " and ending.endswith(b">>"))
            or (_XSTREAM.match(data, offset, min(pos, offset+48)) and ending.endswith(b"endobj")))
    return len(tail[2]), linear


def _envelope(data: bytes) -> int:
    return _structure(data)[0]


def _policy(data, pdf, count, linear=None):
    # Use ordinary opens only. A named, parsed handler is required, never
    # infer Standard from a byte pattern, a revision or a successful open.
    from pypdf import PdfReader
    from pypdf.constants import UserAccessPermissions
    from pypdf.generic import NameObject
    from pypdfium2 import raw

    require(raw.FPDF_DocumentHasValidCrossReferenceTable(pdf) and len(pdf) == count)
    revision = raw.FPDF_GetSecurityHandlerRevision(pdf)
    with closing(PdfReader(BytesIO(data), strict=True, root_object_recovery_limit=0,
                           xref_stream_maximum_entries=500_000)) as meta:
        if meta.is_encrypted:
            handler = meta.trailer["/Encrypt"]
            require(isinstance(handler["/Filter"], NameObject) and handler["/Filter"] == "/Standard"
                    and revision in (2, 3, 4, 5, 6) and handler["/R"] == revision
                    and meta.are_permissions_valid is True
                    and meta.user_access_permissions & UserAccessPermissions.EXTRACT
                    and raw.FPDF_GetDocUserPermissions(pdf) & 0x10
                    and raw.FPDF_GetDocPermissions(pdf) & 0x10)
            security = f"standard-r{revision}"
        else:
            require(revision == -1 and "/Encrypt" not in meta.trailer)
            security = "plain"
        require(len(meta.pages) == count)
        if linear is not None:
            linear.agree(data, meta, count)
        return security


@contextmanager
def opened(data: bytes, ref: dict, count: int):
    """Verify the exact approved bytes before exposing a single page."""
    import pypdfium2 as pdfium

    require(type(data) is bytes and 0 < len(data) <= 64*1024**2)
    require(type(count) is int and 1 <= count <= 1024)
    portable._ref(ref, ref["key"])
    require(core.matches(rf"sources/{core.SLUG}/{core.SLUG}/{core.SLUG}\.pdf", ref["key"])
            and sha256(data).hexdigest() == ref["sha256"])
    padding, linear = _structure(data)
    with closing(pdfium.PdfDocument(data)) as pdf:
        security = _policy(data, pdf, count, linear)
        yield pdf, dict(schema="local-pages/v1", security=security, padding=padding)
