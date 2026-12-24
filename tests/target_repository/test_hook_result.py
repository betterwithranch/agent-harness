import pytest

from target_repository.answer import Answer
from target_repository.hook_event import HookEvent
from target_repository.hook_result import HookResult


@pytest.mark.parametrize(
    ("exit_code", "stdout", "stderr", "block_reason"),
    [
        (2, "", "broken\n", "broken"),
        (0, '{"decision": "block", "reason": "fix it"}', "", "fix it"),
    ],
)
def test_block_reason_is_why_the_agent_must_keep_working(exit_code, stdout, stderr, block_reason):
    assert HookResult(exit_code, stdout, stderr).block_reason == block_reason


def test_system_message_is_what_the_hook_tells_the_user():
    assert HookResult(0, '{"systemMessage": "a warning"}', "").system_message == "a warning"


def test_additional_context_is_what_the_hook_tells_the_agent():
    stdout = '{"hookSpecificOutput": {"additionalContext": "use uv"}}'

    assert HookResult(0, stdout, "").additional_context == "use uv"


@pytest.mark.parametrize(
    ("exit_code", "stdout", "plain_output"),
    [
        (0, "use uv\n", "use uv"),
        (0, '{"systemMessage": "a warning"}', None),
        (0, "{}", None),
        (1, "use uv\n", None),
    ],
)
def test_plain_output_is_what_a_successful_hook_prints_without_json(
    exit_code, stdout, plain_output
):
    assert HookResult(exit_code, stdout, "").plain_output == plain_output


@pytest.mark.parametrize(
    ("event_name", "expected_answer"),
    [
        ("Stop", Answer(block_reasons=["check:\nbroken"])),
        ("SessionStart", Answer(system_messages=["check:\nbroken"])),
    ],
)
def test_to_answer_blocks_only_an_event_that_can_be_blocked(event_name, expected_answer):
    event = HookEvent(event_name, None, None, "")

    assert HookResult(2, "", "broken").to_answer(event, "check") == expected_answer
