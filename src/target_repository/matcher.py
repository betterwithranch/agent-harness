import re
from dataclasses import dataclass

_NAME_LIST = re.compile(r"[A-Za-z0-9_\- ,|]+")


@dataclass(frozen=True)
class Matcher:
    """Follows Claude Code, so a hook runs here when it would run there."""

    pattern: str

    def matches(self, value: str) -> bool:
        if self.pattern in ("", "*"):
            return True
        if _NAME_LIST.fullmatch(self.pattern):
            return value in (name.strip() for name in re.split(r"[|,]", self.pattern))
        return re.search(self.pattern, value) is not None
