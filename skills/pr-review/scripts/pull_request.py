from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class PullRequest:
    number: int
    base: str
    head: str

    JQ_FIELDS: ClassVar[str] = r'"\(.number) \(.base.ref) \(.head.label)"'

    @property
    def head_owner(self) -> str:
        return self.head.split(":")[0].lower()

    @classmethod
    def parse(cls, line: str) -> "PullRequest":
        number, base, head = line.split()
        return cls(int(number), base, head)
