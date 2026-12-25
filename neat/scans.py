"""R69. Restore only the four reviewed synthetic scans for the demo generators."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import stat
from typing import Iterator, NamedTuple
import zlib

from PIL import Image


FILE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "scan-sheets.bin"
PACKED_SIZE = 36_329
PACKED_SHA = "de400b2365f2ef7f2a67735c68fe6d90261e4fdc8ba08d78aec2346fccb442cc"
SIZE = 7_387_200


class Scan(NamedTuple):
    offset: int
    size: tuple[int, int]
    source: str
    rgb: str


# Native PDFium inputs and decoded RGB bytes, in archive-free grayscale sheet order.
SHEETS = {
    "7": Scan(0, (1440, 1080),
              "608082bfc69becfc341750f4ddeea5570fc1229ffd6421b07cd811e2872a7a3b",
              "08eee10cea79c77889de22c9d6c3548462d92c383d8488ec6ae049e2ec785c10"),
    "8": Scan(1_555_200, (1440, 1080),
              "bd34b881e386b8d3b9a2b1ae955e6c32c8bc374a2162c22685c5fa2480ff89e2",
              "5a0d44bce03ca87e23e76d09ee18e6c132de264807d3195185d96a76db743247"),
    "9": Scan(3_110_400, (1800, 1188),
              "a0252bfd0ee4d3c14215c4a6b2d44d87272ebcdafca49a93a325aad0bdda3b3e",
              "adbaeb89762233e3b9a530d4d438e65291be12a1fe30568d07a95094aac268f3"),
    "11": Scan(5_248_800, (1800, 1188),
               "6d5ee1bb65e0f3a22aed611a4fbe845c60a20868ca44cbd060aa5408897051c0",
               "2be1b4cc52a8cbcd3ac18a2e07c0a03694dfd1018087d077a0f7442df94a83f2"),
}


def check_packed(data: bytes) -> None:
    if len(data) != PACKED_SIZE or sha256(data).hexdigest() != PACKED_SHA:
        raise ValueError("unexpected scan fixture")


def _inflate(data: bytes) -> bytes:
    stream = zlib.decompressobj()
    pixels = stream.decompress(data, SIZE + 1)
    if len(pixels) != SIZE or not stream.eof or stream.unconsumed_tail or stream.unused_data:
        raise ValueError("invalid scan stream")
    return pixels


def _read() -> bytes:
    for directory in (FILE.parent, FILE.parent.parent):
        if directory.is_symlink() or directory.is_junction():
            raise ValueError("linked scan directory")
    info = FILE.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != PACKED_SIZE:
        raise ValueError("invalid scan file")
    with FILE.open("rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise ValueError("scan file changed")
        packed = stream.read(PACKED_SIZE + 1)
    check_packed(packed)
    return _inflate(packed)


def bind(label: str, source: bytes) -> Scan:
    spec = SHEETS.get(label)
    if spec is None or sha256(source).hexdigest() != spec.source:
        raise ValueError("unexpected scan input")
    return spec


def matches(spec: Scan, image: Image.Image) -> bool:
    return (image.mode == "RGB" and image.size == spec.size
            and sha256(image.tobytes()).hexdigest() == spec.rgb)


@contextmanager
def sheet(label: str, source: bytes) -> Iterator[Image.Image]:
    spec = bind(label, source)
    width, height = spec.size
    pixels = _read()[spec.offset:spec.offset + width * height]
    with Image.frombytes("L", spec.size, pixels) as gray, gray.convert("RGB") as image:
        if not matches(spec, image):
            raise ValueError("scan pixels changed")
        yield image
