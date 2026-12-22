from dataclasses import dataclass


@dataclass(frozen=True)
class GitText:
    """Names git holds, which need not be UTF-8: their bytes survive a round trip."""

    raw: bytes

    @classmethod
    def of(cls, text: str) -> "GitText":
        return cls(text.encode(errors="surrogateescape"))

    @property
    def text(self) -> str:
        return self.raw.decode(errors="surrogateescape")

    @property
    def printable(self) -> str:
        """For a file name, which is shown to the user."""
        return self.raw.decode(errors="replace")
