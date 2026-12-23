import pytest

from review_gate.plugin_options import PluginOptions, load_plugin_options, option_variables


class TestLoadPluginOptions:
    def test_unset_options_use_the_manifest_defaults(self):
        assert load_plugin_options({}) == PluginOptions(
            max_runs=3, required_skills=("code-review", "pr-review")
        )

    def test_a_set_option_overrides_its_default(self):
        environ = {"CLAUDE_PLUGIN_OPTION_MAX_RUNS": "5"}

        assert load_plugin_options(environ).max_runs == 5

    def test_a_skill_list_is_split_on_commas(self):
        environ = {"CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS": "simplify, pr-review"}

        assert load_plugin_options(environ).required_skills == ("simplify", "pr-review")

    @pytest.mark.parametrize("name", ["pr-review:pr-review", "/pr-review", "/pr-review:pr-review"])
    def test_required_skills_are_reduced_to_their_bare_names(self, name):
        environ = {"CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS": name}

        assert load_plugin_options(environ).required_skills == ("pr-review",)

    def test_fractional_max_runs_is_rounded_down(self):
        environ = {"CLAUDE_PLUGIN_OPTION_MAX_RUNS": "2.5"}

        assert load_plugin_options(environ).max_runs == 2


def test_option_variables_load_back_as_the_same_options():
    options = PluginOptions(max_runs=5, required_skills=("simplify", "pr-review"))

    assert load_plugin_options(option_variables(options)) == options
