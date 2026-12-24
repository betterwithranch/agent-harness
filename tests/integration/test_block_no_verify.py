import block_no_verify


def test_blocks_a_command_that_holds_no_verify(run_hook_script):
    payload = {"tool_input": {"command": "git commit --no-verify -m x"}}

    result = run_hook_script(block_no_verify, payload)

    assert result.returncode == block_no_verify.BLOCKING_EXIT_CODE
    assert result.stderr == block_no_verify.NO_VERIFY_NOTICE


def test_passes_a_command_without_no_verify(run_hook_script):
    payload = {"tool_input": {"command": 'git push origin "$BRANCH"'}}

    assert run_hook_script(block_no_verify, payload).returncode == 0
