import check_push_hook_bypass


def test_blocks_a_push_that_skips_the_hooks(run_hook_script):
    payload = {"tool_input": {"command": "git push --no-verify"}}

    result = run_hook_script(check_push_hook_bypass, payload)

    assert result.returncode == check_push_hook_bypass.BLOCKING_EXIT_CODE
    assert result.stderr == check_push_hook_bypass.SKIPPED_HOOKS_NOTICE


def test_passes_a_push_that_keeps_the_hooks(run_hook_script):
    result = run_hook_script(check_push_hook_bypass, {"tool_input": {"command": "git push"}})

    assert result.returncode == 0
