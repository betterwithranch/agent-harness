import pytest
from guard import denial_reason, pushes


@pytest.mark.parametrize(
    "command",
    [
        "git push --no-verify",
        "git push --no-veri origin main",
        "git -c hook.agent-harness.enabled=false push",
        "git -c Hook.agent-harness.Enabled=false push",
        "unset GIT_CONFIG_COUNT && git push",
        "env -u GIT_CONFIG_COUNT git push",
        "GIT_CONFIG_COUNT=0 git push",
        "env -i git push",
        "git send-pack origin main",
        "sudo git push",
        "sudo -u someone git push origin main",
        "/opt/old/git push",
        "git -c core.hooksPath=/dev/null push",
    ],
)
def test_denies_a_push_that_would_skip_the_hook(command):
    assert "would skip the push checks" in str(denial_reason(command, set_up=True))


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin HEAD",
        "git add review_gate/hook.py && git push",
        "cd /srv/git && git push",
    ],
)
def test_allows_a_plain_push(command):
    assert denial_reason(command, set_up=True) is None


def test_denies_any_push_in_a_session_that_was_not_set_up():
    assert "weren't set up" in str(denial_reason("git push", set_up=False))


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        "git stash push -m wip",
        "git commit --no-verify -m x",
        "bundle exec push --no-verify",
    ],
)
def test_only_a_git_push_is_checked(command):
    assert not pushes(command)
