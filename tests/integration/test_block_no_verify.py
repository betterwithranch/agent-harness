import pytest

import block_no_verify


@pytest.mark.parametrize(
    "command", ["git commit --no-verify -m x", "git push --no-veri"], ids=["full", "shortened"]
)
def test_blocks_a_command_that_holds_no_verify(run_hook_script, command):
    result = run_hook_script(block_no_verify, {"tool_input": {"command": command}})

    assert result.returncode == block_no_verify.BLOCKING_EXIT_CODE
    assert result.stderr == block_no_verify.NO_VERIFY_NOTICE


@pytest.mark.parametrize(
    "command",
    [
        'git push origin "$BRANCH"',
        "git pull --no-verify-signatures",
        "git merge --no-verify-s topic",
    ],
)
def test_passes_a_command_that_keeps_the_hooks(run_hook_script, command):
    result = run_hook_script(block_no_verify, {"tool_input": {"command": command}})

    assert result.returncode == 0
