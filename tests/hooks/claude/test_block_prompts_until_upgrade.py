import json
import subprocess

import pytest

from hooks.claude import block_prompts_until_upgrade
from hooks.claude.session_start_upgrade_notice import SessionStartUpgradeNotice


@pytest.fixture
def run_hook(module_command):
    def run(environ):
        return subprocess.run(
            module_command(block_prompts_until_upgrade),
            input=json.dumps({"session_id": "a-session"}),
            env=environ,
            capture_output=True,
            text=True,
            check=False,
        )

    return run


def test_blocks_a_prompt_with_the_recorded_message(run_hook, plugin_environ):
    SessionStartUpgradeNotice(plugin_environ, "a-session").record("A message.")

    result = run_hook(plugin_environ)

    assert result.returncode == 0
    assert json.loads(result.stdout) == {"decision": "block", "reason": "A message."}


def test_allows_a_prompt_without_a_notice(run_hook, plugin_environ):
    result = run_hook(plugin_environ)

    assert result.returncode == 0
    assert result.stdout == ""
