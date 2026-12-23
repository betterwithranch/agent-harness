import pytest

from review_gate import Skill


@pytest.mark.parametrize("reference", ["pr-review", "pr-review:pr-review"])
def test_a_skill_from_a_reference_has_its_bare_name(reference):
    assert Skill.from_reference(reference) == Skill("pr-review")
