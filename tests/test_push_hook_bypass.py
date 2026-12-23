import pytest

from push_hook_bypass import skips_push_hooks


@pytest.mark.parametrize(
    "command",
    [
        "git push --no-verify",
        "git -C repo push origin main --no-verify",
        "cd repo && git push --no-verify 2>&1 | tail -3",
        "git push 2>&1 --no-verify",
        "git push \\\n  --no-verify",
        'git commit -m "it\'s done" && git push --no-verify',
    ],
)
def test_finds_a_push_that_skips_the_hooks(command):
    assert skips_push_hooks(command)


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git commit --no-verify -m push",
        "git push && git commit --no-verify -m x",
        "git push\ngit commit --no-verify -m x",
        'git commit -m "block git push --no-verify" && git push',
    ],
)
def test_passes_over_a_command_that_keeps_the_hooks(command):
    assert not skips_push_hooks(command)
