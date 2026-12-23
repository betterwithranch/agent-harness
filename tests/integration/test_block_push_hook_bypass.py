import pytest

import block_push_hook_bypass


def test_blocks_a_command_that_holds_push_and_no_verify(run_hook_script):
    payload = {"tool_input": {"command": "git push --no-verify"}}

    result = run_hook_script(block_push_hook_bypass, payload)

    assert result.returncode == block_push_hook_bypass.BLOCKING_EXIT_CODE
    assert result.stderr == block_push_hook_bypass.SKIPPED_HOOKS_NOTICE


@pytest.mark.parametrize("command", ['git push origin "$BRANCH"', "git commit --no-verify -m x"])
def test_passes_a_command_that_lacks_either_one(run_hook_script, command):
    result = run_hook_script(block_push_hook_bypass, {"tool_input": {"command": command}})

    assert result.returncode == 0
