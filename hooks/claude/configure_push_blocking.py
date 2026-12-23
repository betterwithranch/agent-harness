import json
import os
import sys

from hooks.claude import hook_input
from hooks.claude.session_env_file import SessionEnvFile
from hooks.claude.session_start_upgrade_notice import SessionStartUpgradeNotice
from hooks.git.pre_push_hook import PrePushHook
from review_gate.git import Git


def main() -> None:
    session_id = hook_input.session_id(json.load(sys.stdin))
    git = Git()
    upgrade_notice = SessionStartUpgradeNotice(os.environ, session_id)
    if not git.supports_config_hooks:
        upgrade_notice.record(git.upgrade_required_message)
        sys.stdout.write(json.dumps({"systemMessage": git.upgrade_required_message}))
        return
    upgrade_notice.withdraw()
    hook_settings = PrePushHook(session_id, os.environ).git_settings()
    SessionEnvFile(os.environ).add_git_settings(hook_settings)


if __name__ == "__main__":
    main()
