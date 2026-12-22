import codecs
import re
from dataclasses import dataclass
from functools import cached_property

from archive import Archive

UTF16_MARKS = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)
# A line break, as written in a file or escaped inside a string such as a JSON value.
_BREAK = rb"(?:\r?\n|(?:\\r)?\\n)[ \t]*"
# A key's header, any armor lines such as `Version:`, then a line holding only base64. The scanner
# can't be relied on for a block longer than the pieces it is given.
PRIVATE_KEY = re.compile(
    rb"-----BEGIN[A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----"
    rb"(?:"
    + _BREAK
    + rb"(?:[A-Za-z-]+: [^\r\n\\]*)?)*"
    + _BREAK
    + rb"""[A-Za-z0-9+/]{40,}={0,2}[ \t]*(?=[\r\n\\"'`]|\Z)"""
)


def short_name(kind: str, sha: str) -> str:
    return f"{kind} {sha[:7]}"


@dataclass(frozen=True)
class PublishedItem:
    label: str
    content: bytes

    @classmethod
    def name_of(cls, path: str) -> "PublishedItem":
        return cls(f"the name of {path}", path.encode())

    @classmethod
    def message_of(cls, kind: str, sha: str, text: bytes) -> "PublishedItem":
        return cls(f"the message of {short_name(kind, sha)}", text)

    @property
    def holds_private_key(self) -> bool:
        return any(map(PRIVATE_KEY.search, self.readings))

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
