"""Read the hooks a repository's settings declare for one event."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

DEFAULT_TIMEOUT_SECONDS = 600
SEPARATORS = "|,"
EXACT_MATCHER = re.compile(rf"[A-Za-z0-9_\- {SEPARATORS}]*")
UNSUPPORTED_FIELDS = ("if", "async", "asyncRewake")


class SettingsError(ValueError):
    """Settings that aren't shaped as Claude Code's are."""


@dataclass(frozen=True)
class CommandHook:
    key: str
    command: str
    args: tuple[str, ...] | None
    """None when the command is a shell line."""
    timeout: float

    @property
    def name(self) -> str:
        return _named(self.command)


@dataclass(frozen=True)
class Rejected:
    """A hook, or a group of them, that can't be run."""

    key: str
    subject: str
    """What was rejected, as it reads after the event's name."""
    problem: str
    failed: bool
    """False for what is left out on purpose, so it isn't tried again."""


def matches(matcher: object, subject: str) -> bool:
    if matcher in (None, "", "*"):
        return True
    if not isinstance(matcher, str):
        raise TypeError("a matcher must be a string")
    if EXACT_MATCHER.fullmatch(matcher):
        return subject in {part.strip() for part in re.split(f"[{SEPARATORS}]", matcher)}
    return re.search(matcher, subject) is not None


def declares_hooks(settings: dict[str, object]) -> bool:
    """Whether the settings declare any hook that isn't disabled."""
    declared = _object(settings, "settings")
    return not declared.get("disableAllHooks") and declared.get("hooks", {}) != {}


def parse(
    settings: dict[str, object], event: str, subject: str | None
) -> list[CommandHook | Rejected]:
    """The hooks for one event. A None subject means the event takes no matcher."""
    if not declares_hooks(settings):
        return []
    hooks: list[CommandHook | Rejected] = []
    groups = _object(settings.get("hooks", {}), "`hooks`").get(event, [])
    for entry in _list(groups, f"`hooks.{event}`"):
        group = _object(entry, f"a `{event}` group")
        matcher = group.get("matcher")
        try:
            wanted = subject is None or matches(matcher, subject)
        except (re.error, TypeError) as error:
            skipped = f"matcher `{matcher}`"
            hooks.append(Rejected(str(matcher), skipped, f"was skipped: {error}", failed=True))
            continue
        if wanted:
            hooks += map(_hook, _list(group.get("hooks", []), f"a `{event}` group's `hooks`"))
    return hooks


def _object(value: object, name: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise SettingsError(f"{name} must be an object")
    return value


def _list(value: object, name: str) -> list[object]:
    if not isinstance(value, list):
        raise SettingsError(f"{name} must be a list")
    return value


def _named(hook: object) -> str:
    """How messages name a hook."""
    return f"hook `{hook}`"


def _hook(declared: object) -> CommandHook | Rejected:
    key = json.dumps(declared, sort_keys=True)

    def rejected(problem: str, *, failed: bool = True) -> Rejected:
        return Rejected(key, subject, f"was not run: {problem}", failed)

    if not isinstance(declared, dict):
        subject = "hook"
        return rejected("not an object.")
    subject = _named(declared.get("command", declared.get("type")))
    unsupported = [name for name in UNSUPPORTED_FIELDS if declared.get(name)]
    if declared.get("type") != "command" or unsupported:
        why = ", ".join(unsupported) or f"type {declared.get('type')}"
        return rejected(f"{why} is not supported.", failed=False)
    command, args = declared.get("command"), declared.get("args")
    timeout = declared.get("timeout", DEFAULT_TIMEOUT_SECONDS)
    if not isinstance(command, str):
        return rejected("`command` must be a string.")
    if "args" in declared and not (
        isinstance(args, list) and all(isinstance(arg, str) for arg in args)
    ):
        return rejected("`args` must be a list of strings.")
    if isinstance(timeout, bool) or not isinstance(timeout, int | float) or timeout <= 0:
        return rejected("`timeout` must be a positive number.")
    return CommandHook(key, command, None if args is None else tuple(args), timeout)
