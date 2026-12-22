import pytest
from guard import denial_reason


@pytest.mark.parametrize(
    "command",
    [
        "git push --no-verify",
        "git push --no-veri origin main",
        "git -c hook.agent-harness.enabled=false push",
        "git -c Hook.agent-harness.Enabled=false push",
        "git config hook.agent-harness.enabled false && git push",
        "git -c core.hooksPath=/dev/null push",
        "unset GIT_CONFIG_COUNT && git push",
        "export GIT_CONFIG_COUNT=0\ngit push",
        "env -u GIT_CONFIG_COUNT git push",
        "GIT_CONFIG_COUNT=0 git push",
        "env -i git push",
        "env -u HOME -i git push",
        "env -i bash -c 'git push'",
        "bash -c 'git push --no-verify'",
        "sudo git push",
        "sudo -u someone git push origin main",
        "cd repo && /opt/old/git push",
        "git send-pack origin main",
    ],
)
def test_denies_a_push_that_would_skip_the_hook(command):
    assert "would skip the push checks" in str(denial_reason(command, set_up=True))


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin HEAD",
        "git add review_gate/hook.py && git push",
        "git push origin su-fix",
        "sudo apt-get update && git push",
        "git -C ~/src/git push",
        'git commit -m "run it with sudo, env -i or --no-verify" && git push',
        "git commit --no-verify -m x && git push",
        "grep -r core.hooksPath . && git push",
        "grep GIT_CONFIG README.md; git push 2>&1 | tail -3",
        "cd /srv/git && git push",
    ],
)
def test_allows_a_harmless_push(command):
    assert denial_reason(command, set_up=True) is None


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git -C dir push origin main",
        "echo start\ngit push",
        "bash -lc 'git push'",
        "echo \"it's\" # don't stop\ngit push",
        "gh pr create --fill",
        "gh repo create name --source . --push",
    ],
)
def test_denies_anything_that_may_push_in_a_session_that_was_not_set_up(command):
    assert "weren't set up" in str(denial_reason(command, set_up=False))


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        "git stash push -m wip",
        'git commit -m "add push button"',
        "bundle exec push --no-verify",
        "gh pr view 1",
    ],
)
def test_only_a_push_is_checked(command):
    assert denial_reason(command, set_up=False) is None
