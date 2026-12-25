"""R01/R02. Bounded two-section linearized originals for the local reader."""
from dataclasses import dataclass
from io import BytesIO
import re

from neat.core import require

_WS = b"\x00\t\n\f\r "
_PROLOG = re.compile(rb"%PDF-[^\r\n]{1,12}[\r\n]\s*(?:%[^\r\n]*[\r\n]\s*)*")
_OBJECT = re.compile(rb"([1-9][0-9]{0,8})\s+0\s+obj\b\s*")
_TABLE = re.compile(rb"xref\s+([0-9]{1,9})[ \t]+([0-9]{1,9})[ \t]*(?:\r\n?|\n)")
_ENTRY = re.compile(rb"([0-9]{10}) ([0-9]{5}) ([nf])(?: \r| \n|\r\n)")
_PLACEHOLDER = re.compile(rb"\s*startxref\s+0{1,10}\s+%%EOF(?:\r\n?|\n)")
_TERMINATOR = re.compile(rb"[\x00\t\n\f\r ]*endobj([\x00\t\n\f\r ]*)")
_MAX = 500_000


class _Direct:
    """Parse bounded dictionaries with pypdf. Never follow indirect pointers here."""
    strict = True

    def get_object(self, obj):
        raise ValueError("indirect structural field")


def _dictionary(data, at, *, stream=False):
    from pypdf.generic import DictionaryObject, StreamObject

    limit = 8*1024**2 if stream else 65536
    buf = BytesIO(data[at:at+limit])
    doc = DictionaryObject.read_from_stream(buf, _Direct())
    require(isinstance(doc, StreamObject) == stream)
    return doc, at+buf.tell()


def _number(doc, name):
    from pypdf.generic import NumberObject

    value = doc.get(name)
    require(type(value) is NumberObject and 0 <= value <= 64*1024**2)
    return int(value)


def _end(data, pos):
    match = re.compile(rb"\s*endobj\b\s*").match(data, pos)
    require(match)
    return match.end()


def _section(data, pos, start, stream):
    """Accept a single contiguous subsection per half. Reject hybrid chains."""
    if stream:
        header = _OBJECT.match(data, pos)
        require(header)
        doc, at = _dictionary(data, header.end(), stream=True)
        size = _number(doc, "/Size")
        require(doc.get("/Type") == "/XRef" and list(doc.get("/Index", [0, size])) == [start, size-start])
        require(0 <= start < size <= _MAX and "/XRefStm" not in doc)
        return doc, _end(data, at), size, pos, int(header[1])
    header = _TABLE.match(data, pos)
    require(header and int(header[1]) == start)
    stop = start + int(header[2])
    require(start < stop <= _MAX)
    at = first = header.end()
    for oid in range(start, stop):
        entry = _ENTRY.match(data, at)
        require(entry)
        at = entry.end()
        if oid == 0:
            require(entry[3] == b"f" and int(entry[1]) == 0 and int(entry[2]) == 65535)
            continue
        actual = _OBJECT.match(data, int(entry[1]))
        require(entry[3] == b"n" and int(entry[2]) == 0 and actual and int(actual[1]) == oid)
    trailer = re.compile(rb"\s*trailer\s*").match(data, at)
    require(trailer)
    doc, at = _dictionary(data, trailer.end())
    require("/XRefStm" not in doc)
    return doc, at, stop, first, None


@dataclass(frozen=True)
class Layout:
    count: int
    page: int
    page_object: int
    begin: int
    end: int
    size: int
    pins: dict
    first_id: int
    main: int

    def _opening_end(self, data, objects):
        """Locate the last physical first-section object independently of /E."""
        from pypdf.generic import read_object

        # The front subsection has the high IDs. Exclude the pinned
        # structural objects, including a hint that may follow page one.
        require(self.page_object >= self.first_id and self.page_object not in self.pins)
        last = max(pos for oid, pos in objects.items() if oid >= self.first_id and oid not in self.pins)
        following = min((pos for oid, pos in objects.items()
                         if oid < self.first_id or (oid in self.pins and pos > last)), default=self.main)
        stop = min(following, self.main)
        require(last < self.end <= stop)
        # Parse just this bounded object. A delimiter inside a stream or an
        # earlier object's end cannot witness the end of the full section.
        body = _OBJECT.match(data, last).end()
        stream = BytesIO(data[body:stop])
        read_object(stream, _Direct())
        terminator = _TERMINATOR.fullmatch(data, body+stream.tell(), stop)
        require(terminator and terminator.start(1) <= self.end)

    def agree(self, data, reader, count):
        """Cross-check every in-file object address against the ordinary reader."""
        require(count == self.count and reader.pages[self.page].indirect_reference.idnum == self.page_object)
        require(all(gen == 0 or not table for gen, table in reader.xref.items()))
        objects = reader.xref[0]
        require(self.begin <= objects.get(self.page_object, -1) < self.end)
        packed = reader.xref_objStm
        require(len(objects) + len(packed) == self.size-1 and objects.keys().isdisjoint(packed))
        require(all(0 < k < self.size and owner in objects for k, (owner, _) in packed.items()))
        require(len(set(objects.values())) == len(objects))
        for oid, offset in objects.items():
            header = _OBJECT.match(data, offset)
            require(0 < oid < self.size and header and int(header[1]) == oid)
        require(all(objects.get(k) == v for k, v in self.pins.items()))
        self._opening_end(data, objects)


def inspect(data: bytes, first: int, terminal: int, padding: int) -> Layout | None:
    """Recognize only an opening linearization dictionary, never a text occurrence."""
    from pypdf.generic import ArrayObject, FloatObject, NumberObject

    prolog = _PROLOG.match(data, 0, 1024)
    start = prolog.end()
    obj = _OBJECT.match(data, start, 1024)
    if not obj or b"/Linearized" not in data[obj.end():1024].split(b"endobj", 1)[0]:
        # Unlike classic pairs, a stream pair may lack the interior EOF.
        # A damaged declaration cannot turn a forward chain into an ordinary file.
        if not data.startswith(b"xref", first):
            header = _OBJECT.match(data, first)
            require(header)
            root, _ = _dictionary(data, header.end(), stream=True)
            require(root.get("/Type") == "/XRef" and
                    ("/Prev" not in root or 0 < _number(root, "/Prev") < first))
        return None
    oid = int(obj[1])
    linear, pos = _dictionary(data, obj.end())
    require(pos <= 1024 and _end(data, pos) == first)
    value = linear.get("/Linearized")
    require(type(value) in (NumberObject, FloatObject) and value == 1)
    length, end, count, opening, table = [_number(linear, k) for k in ("/L", "/E", "/N", "/O", "/T")]
    page = _number(linear, "/P") if "/P" in linear else 0
    require(length in (len(data), len(data)-padding) and 0 <= page < count <= 1024)
    stream = not data.startswith(b"xref", first)
    head, after, size, _, front_id = _section(data, first, oid, stream)
    main = _number(head, "/Prev")
    require(_number(head, "/Size") == size and "/Root" in head and first < after < end <= main < terminal)
    tail, last, low, entry, back_id = _section(data, main, 0, stream)
    require(low == oid and _number(tail, "/Size") in (low, size) and "/Prev" not in tail)
    require(last <= terminal and not data[last:terminal].strip(_WS))
    require(entry-2 <= table < entry and not data[table:entry].strip(_WS))
    require(data.count(b"startxref") == data.count(b"%%EOF") == (1 if stream else 2))
    pins = {oid: start}
    if stream:
        require(front_id != back_id and front_id != oid and back_id != oid)
        pins.update({front_id: first, back_id: main})
    else:
        marker = _PLACEHOLDER.match(data, after)
        require(marker)
        after = marker.end()
    require(after < end)
    hints = linear.get("/H")
    require(type(hints) is ArrayObject and len(hints) in (2, 4) and all(type(v) is NumberObject for v in hints))
    boundary = after
    for off, size_hint in zip(hints[::2], hints[1::2], strict=True):
        require(boundary <= off < off+size_hint <= main)
        obj = _OBJECT.match(data, off)
        require(obj and int(obj[1]) not in pins)
        boundary = off + size_hint
        hint, at = _dictionary(data, obj.end(), stream=True)
        require(at < boundary and data[at:boundary].strip(_WS) == b"endobj")
        if off == hints[0]:
            _number(hint, "/S")
        pins[int(obj[1])] = off
    return Layout(count, page, opening, after, end, size, pins, oid, main)
