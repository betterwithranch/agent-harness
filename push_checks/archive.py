import bz2
import gzip
import io
import lzma
import tarfile
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import dataclass

MAX_DEPTH = 8
COMPRESSIONS = {b"\x1f\x8b": gzip.decompress, b"BZh": bz2.decompress, b"\xfd7zXZ": lzma.decompress}
# What a damaged, encrypted or unusual archive raises. Its own bytes are still scanned.
UNREADABLE = (
    zipfile.BadZipFile,
    tarfile.TarError,
    lzma.LZMAError,
    zlib.error,
    EOFError,
    OSError,
    RuntimeError,
    ValueError,
)


@dataclass(frozen=True)
class Archive:
    content: bytes

    def unpacked(self, depth: int = MAX_DEPTH) -> list[bytes]:
        """Every member's name and content, and those of the archives among them."""
        if not depth:
            return []
        found = []
        try:
            for part in self._members():
                found += [part, *Archive(part).unpacked(depth - 1)]
        except UNREADABLE:
            pass
        return found

    def _members(self) -> Iterator[bytes]:
        stream = io.BytesIO(self.content)
        if zipfile.is_zipfile(stream):
            with zipfile.ZipFile(stream) as archive:
                for member in archive.infolist():
                    yield member.filename.encode()
                    if not member.is_dir():
                        yield archive.read(member)
        elif self._is_tar():
            with tarfile.open(fileobj=io.BytesIO(self.content)) as archive:
                for member in archive:
                    yield member.name.encode(errors="surrogateescape")
                    file = archive.extractfile(member) if member.isfile() else None
                    if file:
                        yield file.read()
        else:
            for start, decompress in COMPRESSIONS.items():
                if self.content.startswith(start):
                    yield decompress(self.content)

    def _is_tar(self) -> bool:
        try:
            with tarfile.open(fileobj=io.BytesIO(self.content)):
                return True
        except UNREADABLE:
            return False
