from dataclasses import dataclass


@dataclass(frozen=True)
class ChangedFile:
    sha: str
    path: str

    @classmethod
    def from_diff_tree(cls, output: bytes) -> list["ChangedFile"]:
        # Plain and combined entries both hold the new object's ID second to last.
        fields = output.split(b"\0")[:-1]
        return [
            cls(status.split()[-2].decode(), path.decode(errors="replace"))
            for status, path in zip(fields[::2], fields[1::2], strict=True)
        ]


@dataclass(frozen=True)
class GitObject:
    sha: str
    kind: str
    content: bytes

    @classmethod
    def from_batch(cls, output: bytes) -> list["GitObject"]:
        objects, offset = [], 0
        while offset < len(output):
            start = output.index(b"\n", offset) + 1
            sha, kind, size = output[offset : start - 1].decode().split()
            objects.append(cls(sha, kind, output[start : start + int(size)]))
            offset = start + int(size) + 1
        return objects
