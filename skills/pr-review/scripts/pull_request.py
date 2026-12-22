from dataclasses import dataclass
from typing import ClassVar

from github_name import fold_case


@dataclass(frozen=True)
class PullRequest:
    number: int
    base: str
    head: str

    JQ_FIELDS: ClassVar[str] = r'"\(.number) \(.base.ref) \(.head.label)"'

    @property
    def head_owner(self) -> str:
        return fold_case(self.head.split(":")[0])

    @classmethod
    def parse(cls, line: str) -> "PullRequest":
        number, base, head = line.split()
        return cls(int(number), base, head)
