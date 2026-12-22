import os
from pathlib import Path

import pytest
from changes import git
from conftest import commit
from gate import (
    GateConfig,
    MissingReviews,
    NotCounted,
    ReviewGate,
    ReviewLog,
    RunCapReached,
    UnknownRepository,
    UnseenChanges,
    push_directories,
)

REQUIRED = ("code-review", "simplify", "pr-review")


@pytest.fixture
def log(tmp_path):
    return ReviewLog(tmp_path / "log", "session")


@pytest.fixture
def review_gate(log):
    return ReviewGate(GateConfig(max_runs=3, required_skills=REQUIRED), log)


@pytest.fixture
def changed(repo):
    (repo / "app.py").write_text("two\n")
    return repo


def review(review_gate, repo, *skills):
    return [review_gate.skill_started(skill, repo) for skill in skills or REQUIRED]


class TestPushBlocked:
    def test_blocks_push_until_every_required_skill_ran(self, review_gate, changed):
        assert review_gate.push_blocked("git push", changed) == MissingReviews(REQUIRED)

        review(review_gate, changed, "code-review")
        assert review_gate.push_blocked("git push", changed) == MissingReviews(REQUIRED[1:])

        review(review_gate, changed, "simplify", "pr-review")
        assert review_gate.push_blocked("git push", changed) is None

    def test_skills_must_run_in_order(self, review_gate, changed):
        review(review_gate, changed, "simplify", "code-review", "pr-review")

        assert review_gate.push_blocked("git push", changed) == MissingReviews(REQUIRED[1:])

    def test_reviewed_changes_may_be_committed_afterwards(self, review_gate, changed):
        (changed / "new.py").write_text("new\n")
        review(review_gate, changed)
        commit(changed)

        assert review_gate.push_blocked("git push", changed) is None

    @pytest.mark.parametrize(
        "edit",
        [
            lambda repo: (repo / "app.py").write_text("three\n"),
            lambda repo: (repo / "app.py").write_text("three\n") and commit(repo),
            lambda repo: (repo / "app.py").unlink(),
            lambda repo: (repo / "app.py").chmod(0o755),
        ],
        ids=["edit", "commit", "deletion", "mode"],
    )
    def test_blocks_a_change_made_after_the_reviews(self, review_gate, changed, edit):
        review(review_gate, changed)
        edit(changed)

        assert review_gate.push_blocked("git push", changed) == UnseenChanges(
            ("app.py",), "pr-review"
        )

    def test_blocks_unreviewed_commit_hidden_by_the_working_tree(self, review_gate, changed):
        review(review_gate, changed)
        (changed / "app.py").write_text("unreviewed\n")
        commit(changed)
        (changed / "app.py").write_text("two\n")

        assert review_gate.push_blocked("git push", changed) == UnseenChanges(
            ("app.py",), "pr-review"
        )

    def test_one_later_review_covers_the_fixes(self, review_gate, changed):
        review(review_gate, changed)
        (changed / "app.py").write_text("fixed\n")
        review(review_gate, changed, "pr-review")

        assert review_gate.push_blocked("git push", changed) is None

    def test_names_no_skill_once_all_reached_the_cap(self, review_gate, changed):
        for _ in range(3):
            review(review_gate, changed)
        (changed / "app.py").write_text("fixed\n")

        assert review_gate.push_blocked("git push", changed) == UnseenChanges(("app.py",), None)

    def test_reviews_of_other_files_do_not_count(self, review_gate, changed):
        for _ in range(3):
            review(review_gate, changed)
        (changed / "app.py").write_text("one\n")
        (changed / "next.py").write_text("next\n")

        assert review_gate.push_blocked("git push", changed) == MissingReviews(REQUIRED)

    def test_allows_any_push_when_no_skill_is_required(self, log, changed):
        gate = ReviewGate(GateConfig(max_runs=3, required_skills=()), log)

        assert gate.push_blocked("git push", changed) is None

    def test_a_review_of_no_changes_does_not_count(self, review_gate, repo):
        assert review(review_gate, repo) == [NotCounted(skill) for skill in REQUIRED]
        (repo / "app.py").write_text("two\n")

        assert review_gate.push_blocked("git push", repo) == MissingReviews(REQUIRED)

    def test_reviews_a_repository_with_no_commits(self, review_gate, tmp_path):
        new = tmp_path / "new"
        git(tmp_path, "init", str(new))
        (new / "app.py").write_text("one\n")
        review(review_gate, new)

        assert review_gate.push_blocked("cd new && git push", tmp_path) is None

    def test_blocks_a_push_from_outside_a_repository(self, review_gate, tmp_path):
        assert review_gate.push_blocked("git push", tmp_path) == UnknownRepository(tmp_path)

    def test_follows_cd_to_the_pushed_repository(self, review_gate, changed, tmp_path):
        command = f'cd "{changed}" && git push'

        assert review_gate.push_blocked(command, tmp_path) == MissingReviews(REQUIRED)

    def test_leaves_the_index_as_it_was(self, review_gate, changed):
        (changed / "new.py").write_text("new\n")
        index = (changed / ".git" / "index").read_bytes()

        review(review_gate, changed)

        assert (changed / ".git" / "index").read_bytes() == index


class TestPushDirectories:
    @pytest.mark.parametrize(
        ("command", "directory"),
        [
            ("git push", "/work"),
            ("git -C repo push origin HEAD", "/work/repo"),
            ('git -C "my repo" push', "/work/my repo"),
            ("git -c core.x=1 push", "/work"),
            ("git --no-pager push", "/work"),
            ("cd /x && git push --force-with-lease", "/x"),
            ("git -C ../other log -1 && git push", "/work"),
            ("grep -C 3 foo f; git push", "/work"),
            ("git commit -F - <<'EOF' && git push\nmessage\nEOF", "/work"),
        ],
    )
    def test_finds_where_the_push_runs(self, command, directory):
        assert push_directories(command, Path("/work")) == [Path(directory)]

    @pytest.mark.parametrize(
        "command",
        [
            "git status",
            'git commit -m "explain the git push gate"',
            "git log --grep push",
            "git -c push.default=current status",
            "cat > notes.md <<'EOF'\nthen git push\nEOF\n",
        ],
    )
    def test_ignores_commands_that_do_not_push(self, command):
        assert push_directories(command, Path("/work")) == []


class TestDenialMessages:
    @pytest.mark.parametrize(
        "denial",
        [MissingReviews(("code-review",)), UnseenChanges(("app.py",), "code-review")],
    )
    def test_asks_code_review_for_every_finding(self, denial):
        assert "/code-review --max-findings all" in denial.message

    def test_adds_no_option_to_other_skills(self):
        message = MissingReviews(("simplify", "pr-review")).message

        assert "run /simplify, then /pr-review from" in message


class TestSkillStarted:
    def test_ignores_skills_the_gate_does_not_require(self, review_gate, log, changed):
        assert review_gate.skill_started("verify", changed) is None
        assert log.of(changed) == []

    def test_third_run_reports_the_cap(self, review_gate, changed):
        runs = [review_gate.skill_started("code-review", changed) for _ in range(3)]

        assert runs == [None, None, RunCapReached("code-review", 3, 3)]


class TestReviewLog:
    def test_reviews_persist_for_a_new_instance_of_the_same_session(self, tmp_path):
        ReviewLog(tmp_path, "a").add(tmp_path, "code-review", {("app.py", "hash")})

        assert ReviewLog(tmp_path, "a").of(tmp_path) == [("code-review", {("app.py", "hash")})]
        assert ReviewLog(tmp_path, "b").of(tmp_path) == []

    def test_interrupted_write_keeps_the_previous_reviews(self, tmp_path, monkeypatch):
        ReviewLog(tmp_path, "session").add(tmp_path, "code-review", set())

        def interrupted(*_):
            raise OSError

        monkeypatch.setattr(os, "replace", interrupted)
        with pytest.raises(OSError):
            ReviewLog(tmp_path, "session").add(tmp_path, "pr-review", set())

        assert ReviewLog(tmp_path, "session").of(tmp_path) == [("code-review", set())]
        assert [path.name for path in tmp_path.iterdir()] == ["session.json"]
