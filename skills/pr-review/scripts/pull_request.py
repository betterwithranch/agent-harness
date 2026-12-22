from dataclasses import dataclass


@dataclass(frozen=True)
class PullRequest:
    number: int
    base: str

    @classmethod
    def parse(cls, line: str) -> "PullRequest":
        number, base = line.split()
        return cls(int(number), base)
