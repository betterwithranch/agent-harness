import json
import os
import sys

from hooks.claude import hook_input
from hooks.claude.session_env_file import SessionEnvFile
from hooks.git.pre_push_hook import PrePushHook
from review_gate.git import Git


def main() -> None:
    session_id = hook_input.session_id(json.load(sys.stdin))
    git = Git()
    if not git.supports_config_hooks:
        sys.stdout.write(json.dumps({"systemMessage": git.upgrade_required_message}))
        return
    hook_settings = PrePushHook(session_id, os.environ).git_settings()
    SessionEnvFile(os.environ).add_git_settings(hook_settings)


if __name__ == "__main__":
    main()
