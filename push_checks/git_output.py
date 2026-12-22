import re
from dataclasses import dataclass

# A header's further lines are indented by one space.
MERGED_TAG = re.compile(rb"^mergetag (.*(?:\n .*)*)", re.MULTILINE)
# A tag keeps its own name, which can differ from the ref it is pushed as.
TAG_NAME = re.compile(rb"^tag (.*)$", re.MULTILINE)


def shown_name(raw: bytes) -> str:
    return raw.decode(errors="replace")


@dataclass(frozen=True)
class ChangedFile:
    sha: str
    path: str
    added: bool

    @classmethod
    def from_diff_tree(cls, output: bytes) -> list["ChangedFile"]:
        # Plain and combined entries both hold the new object's ID second to last.
        fields = output.split(b"\0")[:-1]
        files = []
        for status, path in zip(fields[::2], fields[1::2], strict=True):
            *_, sha, letters = status.split()
            added = set(letters) == set(b"A")
            files.append(cls(sha.decode(), shown_name(path), added))
        return files


@dataclass(frozen=True)
class GitObject:
    sha: str
    kind: str
    content: bytes

    @property
    def published_text(self) -> bytes:
        # The headers are left out: every commit and tag carries addresses in them.
        headers, _, message = self.content.partition(b"\n\n")
        # A merged tag is carried whole in a header, so its message is published too.
        merged = [
            GitObject(self.sha, "tag", tag.replace(b"\n ", b"\n")).published_text
            for tag in MERGED_TAG.findall(headers)
        ]
        return b"\n".join([*TAG_NAME.findall(headers), message, *merged])

    @classmethod
    def from_batch(cls, output: bytes) -> list["GitObject"]:
        objects, offset = [], 0
        while offset < len(output):
            start = output.index(b"\n", offset) + 1
            sha, kind, size = output[offset : start - 1].decode().split()
            objects.append(cls(sha, kind, output[start : start + int(size)]))
            offset = start + int(size) + 1
        return objects
