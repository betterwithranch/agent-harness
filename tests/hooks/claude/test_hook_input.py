import pytest

from hooks.claude.hook_input import HookInput


def test_from_payload_keeps_the_whole_payload():
    payload = {"session_id": "a-session", "stop_hook_active": True}

    assert HookInput.from_payload(payload) == HookInput("a-session", payload)


def test_from_payload_rejects_a_payload_that_is_not_an_object():
    with pytest.raises(TypeError):
        HookInput.from_payload([])
