import pytest

from review_policy.review_effort import is_effort_too_low


@pytest.mark.parametrize("skill_args", ["", "low", "--fix", "--fix medium", "123", "mediumish"])
def test_a_code_review_without_a_leading_sufficient_level_is_too_low(skill_args):
    assert is_effort_too_low("code-review", skill_args)


@pytest.mark.parametrize("skill_args", ["medium", "high 123", "xhigh", "max --fix", "ultra"])
def test_a_code_review_at_medium_or_higher_is_not_too_low(skill_args):
    assert not is_effort_too_low("code-review", skill_args)


def test_another_skill_needs_no_effort_level():
    assert not is_effort_too_low("simplify", "")
