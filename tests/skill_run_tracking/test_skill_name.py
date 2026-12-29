import pytest

from skill_run_tracking.skill_name import parse_skill_name


@pytest.mark.parametrize("skill_reference", ["pr-review", "pr-review:pr-review"])
def test_parses_the_name_without_a_plugin_prefix(skill_reference):
    assert parse_skill_name(skill_reference) == "pr-review"
