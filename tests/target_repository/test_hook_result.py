import pytest

from target_repository.hook_result import HookResult


@pytest.mark.parametrize(
    ("exit_code", "stdout", "stderr", "block_reason"),
    [
        (2, "", "broken\n", "broken"),
        (0, '{"decision": "block", "reason": "fix it"}', "", "fix it"),
        (0, '{"systemMessage": "a warning"}', "", None),
        (0, "", "", None),
        (1, "", "crashed", None),
        (0, '\n{"decision": "block", "reason": "fix it"}\n', "", "fix it"),
        (0, '{"decision": "block"}', "", ""),
        (0, "{lint ok}", "", None),
        (1, '{"decision": "block", "reason": "fix it"}', "", "fix it"),
    ],
)
def test_block_reason_is_why_the_agent_must_keep_working(exit_code, stdout, stderr, block_reason):
    assert HookResult(exit_code, stdout, stderr).block_reason == block_reason


def test_system_message_is_what_the_hook_tells_the_user():
    assert HookResult(0, '{"systemMessage": "a warning"}', "").system_message == "a warning"
