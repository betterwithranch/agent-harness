import json

import pytest
from config import MANIFEST as MANIFEST_PATH
from config import gate_config, session_gate
from gate import GateConfig

MANIFEST = json.loads(MANIFEST_PATH.read_text())


class TestGateConfig:
    def test_unset_options_use_the_manifest_defaults(self):
        assert gate_config(MANIFEST, {}) == GateConfig(
            max_runs=3, required_skills=("code-review", "pr-review")
        )

    def test_set_options_override_the_defaults(self):
        environ = {
            "CLAUDE_PLUGIN_OPTION_MAX_RUNS": "5",
            "CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS": "simplify, pr-review",
        }

        assert gate_config(MANIFEST, environ) == GateConfig(
            max_runs=5, required_skills=("simplify", "pr-review")
        )

    @pytest.mark.parametrize("name", ["pr-review:pr-review", "/pr-review", "/pr-review:pr-review"])
    def test_required_skills_drop_their_slash_and_plugin_prefix(self, name):
        environ = {"CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS": name}

        assert gate_config(MANIFEST, environ).required_skills == ("pr-review",)

    def test_fractional_max_runs_is_rounded_down(self):
        environ = {"CLAUDE_PLUGIN_OPTION_MAX_RUNS": "2.5"}

        assert gate_config(MANIFEST, environ).max_runs == 2


class TestSessionGate:
    def test_counts_are_those_of_the_session(self, tmp_path):
        environ = {"CLAUDE_PLUGIN_DATA": str(tmp_path)}
        session_gate("a", environ).skill_ran("code-review")

        missing_a = session_gate("a", environ).missing_reviews()
        assert missing_a and missing_a.skills == ("pr-review",)
        missing_b = session_gate("b", environ).missing_reviews()
        assert missing_b and missing_b.skills == ("code-review", "pr-review")
