import codecs
from dataclasses import dataclass

UTF16_MARKS = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)


@dataclass(frozen=True)
class PublishedItem:
    label: str
    content: bytes
    path: str = ""

    @property
    def readings(self) -> list[bytes]:
        readings = [self.content]
        if self.content.startswith(UTF16_MARKS):
            readings.append(self.content.decode("utf-16", errors="replace").encode())
        if b"\0" in self.content:
            # Without a byte order mark, ASCII text in a wide encoding is its bytes among zeros.
            readings.append(self.content.replace(b"\0", b""))
        return readings
