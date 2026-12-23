import json
import re
from dataclasses import dataclass

from repo_hooks.command_hook import DEFAULT_TIMEOUT_SECONDS, CommandHook
from repo_hooks.hook_event import HookEvent
from repo_hooks.json_value import JsonValue

# Fields that change how a hook runs, so running it as a plain shell line would be wrong.
UNSUPPORTED_FIELDS = ("args", "async", "asyncRewake")
# A matcher of only these characters is a list of exact names, as Claude Code reads it.
NAME_LIST_MATCHER = re.compile(r"[A-Za-z0-9_\- |,]*")


@dataclass(frozen=True)
class HookSettings:
    """The hooks a repository's `.claude/settings.json` declares."""

    settings: dict[str, JsonValue]

    @classmethod
    def from_text(cls, text: str) -> "HookSettings":
        return cls(json.loads(text) if text.strip() else {})

    def command_hooks(self, event: HookEvent, source: str | None = None) -> list[CommandHook]:
        """The hooks for `event`. `source` is what a group's matcher must match, for an event
        that has matchers.
        """
        if self.settings.get("disableAllHooks"):
            return []
        hooks = []
        for group in self.settings.get("hooks", {}).get(event.value, []):
            matcher = group.get("matcher")
            try:
                wanted = source is None or _matches(matcher, source)
            except (re.error, TypeError) as error:
                rejection = f"matcher `{matcher}` was skipped: {error}"
                hooks.append(CommandHook("", rejection=rejection))
                continue
            if wanted:
                # Claude Code never runs a hook with `if` on these events.
                declared = (
                    hook for hook in group["hooks"] if not (isinstance(hook, dict) and "if" in hook)
                )
                hooks += map(_command_hook, declared)
        return hooks


def _command_hook(declared: JsonValue) -> CommandHook:
    if not isinstance(declared, dict):
        return CommandHook("", rejection="a hook that is not an object was not run.")
    command = declared.get("command")
    timeout = declared.get("timeout", DEFAULT_TIMEOUT_SECONDS)
    unsupported = ", ".join(field for field in UNSUPPORTED_FIELDS if declared.get(field))
    if declared.get("type") != "command":
        unsupported = f"type {declared.get('type')}"
    elif declared.get("shell", "bash") != "bash":
        unsupported = f"shell {declared['shell']}"
    if unsupported:
        return CommandHook("", rejection=f"a hook was not run: {unsupported} is not supported.")
    if not isinstance(command, str):
        return CommandHook("", rejection="a hook was not run: `command` must be a string.")
    if not isinstance(timeout, int | float) or timeout <= 0:
        return CommandHook(command, rejection=f"`{command}` was not run: invalid `timeout`.")
    return CommandHook(command, float(timeout))


def _matches(matcher: str | None, source: str) -> bool:
    if matcher in (None, "", "*"):
        return True
    if NAME_LIST_MATCHER.fullmatch(matcher):
        return source in {name.strip() for name in re.split(r"[|,]", matcher)}
    return re.search(matcher, source) is not None
