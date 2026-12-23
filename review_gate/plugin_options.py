import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path

from review_gate.skill_name import strip_plugin_prefix

MANIFEST = Path(__file__).resolve().parents[1] / ".claude-plugin" / "plugin.json"
LIST_SEPARATOR = ","


@dataclass(frozen=True)
class PluginOptions:
    max_runs: int
    required_skills: tuple[str, ...]


def _option_variable(name: str) -> str:
    return f"CLAUDE_PLUGIN_OPTION_{name.upper()}"


def load_plugin_options(environ: Mapping[str, str]) -> PluginOptions:
    # Claude Code exports only the options the user has set, so defaults come from the manifest.
    declared = json.loads(MANIFEST.read_text())["userConfig"]
    values = {
        name: environ.get(_option_variable(name), option["default"])
        for name, option in declared.items()
    }
    return PluginOptions(
        max_runs=int(float(values["max_runs"])),
        required_skills=_parse_skills(values["required_skills"]),
    )


def option_variables(options: PluginOptions) -> dict[str, str]:
    return {
        _option_variable(name): LIST_SEPARATOR.join(value)
        if isinstance(value, tuple)
        else str(value)
        for name, value in asdict(options).items()
    }


def _parse_skills(value: str | list[str]) -> tuple[str, ...]:
    # Claude Code exports a list option as one comma-separated string.
    names = value if isinstance(value, list) else value.split(LIST_SEPARATOR)
    return tuple(
        strip_plugin_prefix(name.strip().removeprefix("/")) for name in names if name.strip()
    )
