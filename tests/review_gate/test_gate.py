import pytest
from gate import GateConfig, MissingReviews, ReviewGate, RunCapReached, RunCounts


@pytest.fixture
def counts(tmp_path):
    return RunCounts(tmp_path, "session")


@pytest.fixture
def review_gate(counts):
    config = GateConfig(max_runs=3, required_skills=("code-review", "pr-review"))
    return ReviewGate(config, counts)


class TestPushBlocked:
    def test_blocks_push_until_every_required_skill_ran(self, review_gate):
        assert review_gate.push_blocked("git push") == MissingReviews(
            ("code-review", "pr-review"), max_runs=3
        )

        review_gate.skill_ran("code-review")
        assert review_gate.push_blocked("git push") == MissingReviews(("pr-review",), max_runs=3)

        review_gate.skill_ran("pr-review")
        assert review_gate.push_blocked("git push") is None

    @pytest.mark.parametrize(
        "command",
        [
            "git push",
            "git -C repo push origin HEAD",
            "git --no-pager push",
            "git -c core.x=1 push",
            "git push;ls",
            "cd x && git push --force-with-lease",
        ],
    )
    def test_blocks_push(self, review_gate, command):
        assert review_gate.push_blocked(command) == MissingReviews(
            ("code-review", "pr-review"), max_runs=3
        )

    @pytest.mark.parametrize(
        "command",
        [
            "git commit -m x",
            'git commit -m "push fix"',
            "git log --grep push",
            "git -c push.default=current status",
            "git pull",
            "gh pr ready 1",
            "ls",
        ],
    )
    def test_allows_commands_that_do_not_push(self, review_gate, command):
        assert review_gate.push_blocked(command) is None

    def test_message_names_the_missing_skills_and_the_cap(self):
        message = MissingReviews(("code-review", "pr-review"), max_runs=3).message

        assert message == (
            "Before pushing, run /code-review, /pr-review in this session and fix what it "
            "finds. Run each at most 3 times."
        )


class TestSkillRan:
    def test_ignores_skills_the_gate_does_not_require(self, review_gate, counts):
        assert review_gate.skill_ran("simplify") is None
        assert counts.of("simplify") == 0

    def test_third_run_reports_the_cap(self, review_gate):
        assert [review_gate.skill_ran("code-review") for _ in range(2)] == [None, None]
        assert review_gate.skill_ran("code-review") == RunCapReached("code-review", 3, 3)

    def test_cap_message_tells_the_agent_to_stop(self):
        message = RunCapReached("code-review", runs=3, max_runs=3).message

        assert message == (
            "`code-review` has run 3 times, the cap of 3 runs. "
            "Don't run it again. Fix what it found, or report what remains."
        )
