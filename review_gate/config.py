import json
from collections.abc import Mapping
from pathlib import Path
from typing import TypedDict

from gate import GateConfig, ReviewGate, RunCounts
from plugin_options import split_list

MANIFEST = Path(__file__).resolve().parents[1] / ".claude-plugin" / "plugin.json"


class _SkillsOption(TypedDict):
    default: list[str]


class _RunsOption(TypedDict):
    default: int


class _Options(TypedDict):
    required_skills: _SkillsOption
    max_runs: _RunsOption


class _Manifest(TypedDict):
    userConfig: _Options


def skill_name(raw: str) -> str:
    """Drop a plugin prefix: `pr-review:pr-review` and `pr-review` are one skill."""
    return raw.rsplit(":", 1)[-1]


def gate_config(manifest: _Manifest, environ: Mapping[str, str]) -> GateConfig:
    # Claude Code exports only the options the user has set, so defaults come from the manifest.
    options = manifest["userConfig"]
    max_runs = environ.get("CLAUDE_PLUGIN_OPTION_MAX_RUNS", options["max_runs"]["default"])
    skills = environ.get("CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS")
    required_skills = (
        options["required_skills"]["default"]
        if skills is None
        else [skill_name(name.removeprefix("/")) for name in split_list(skills)]
    )
    return GateConfig(max_runs=int(float(max_runs)), required_skills=tuple(required_skills))


def session_gate(session_id: str, environ: Mapping[str, str]) -> ReviewGate:
    counts = RunCounts(Path(environ["CLAUDE_PLUGIN_DATA"]) / "review-gate", session_id)
    return ReviewGate(gate_config(json.loads(MANIFEST.read_text()), environ), counts)
