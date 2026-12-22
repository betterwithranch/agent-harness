import codecs
from dataclasses import dataclass
from functools import cached_property

from archive import Archive

UTF16_MARKS = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)


@dataclass(frozen=True)
class PublishedItem:
    label: str
    content: bytes

    @cached_property
    def readings(self) -> list[bytes]:
        readings = []
        for content in [self.content, *Archive(self.content).unpacked()]:
            readings.append(content)
            if content.startswith(UTF16_MARKS):
                readings.append(content.decode("utf-16", errors="replace").encode())
            if b"\0" in content:
                # Without a byte order mark, ASCII text in a wide encoding is its bytes among zeros.
                readings.append(content.replace(b"\0", b""))
        return readings
