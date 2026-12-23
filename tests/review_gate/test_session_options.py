from review_gate.plugin_options import PluginOptions
from review_gate.session_options import SessionOptions


def test_saved_options_are_read_back(plugin_environ):
    options = PluginOptions(max_runs=5, required_skills=("simplify", "pr-review"))

    SessionOptions(plugin_environ, "a-session").save(options)

    assert SessionOptions(plugin_environ, "a-session").saved() == options


def test_a_session_without_saved_options_has_none(plugin_environ):
    assert SessionOptions(plugin_environ, "a-session").saved() is None
