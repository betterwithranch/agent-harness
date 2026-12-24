from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class PullRequest:
    number: int
    base: str
    head: str

    JQ_FIELDS: ClassVar[str] = r'"\(.number) \(.base.ref) \(.head.label)"'

    @property
    def head_branch(self) -> str:
        return self.head.split(":", 1)[-1]

    @classmethod
    def parse(cls, line: str) -> "PullRequest":
        number, base, head = line.split()
        return cls(int(number), base, head)
