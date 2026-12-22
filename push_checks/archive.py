import bz2
import gzip
import io
import lzma
import tarfile
import zipfile
import zlib
from collections.abc import Iterator
from contextlib import suppress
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
        for start, decompress in COMPRESSIONS.items():
            if self.content.startswith(start):
                # A compressed tar comes out whole, with its headers, and is unpacked in turn.
                yield decompress(self.content)
                return
        # Tar goes first: a zip near the end of a tar would pass for the whole file.
        if tar := self._tar():
            with tar as archive:
                for member in archive:
                    yield member.name.encode(errors="surrogateescape")
                    file = archive.extractfile(member) if member.isfile() else None
                    if file:
                        yield file.read()
        elif zipfile.is_zipfile(io.BytesIO(self.content)):
            with zipfile.ZipFile(io.BytesIO(self.content)) as archive:
                for member in archive.infolist():
                    yield member.filename.encode()
                    # An encrypted or unusual member must not hide the ones after it.
                    with suppress(*UNREADABLE):
                        if not member.is_dir():
                            yield archive.read(member)

    def _tar(self) -> tarfile.TarFile | None:
        try:
            tar = tarfile.open(fileobj=io.BytesIO(self.content), mode="r:")  # noqa: SIM115
            # Zeros alone read as an empty tar, and a zip can follow them.
            return tar if tar.next() else None
        except UNREADABLE:
            return None
