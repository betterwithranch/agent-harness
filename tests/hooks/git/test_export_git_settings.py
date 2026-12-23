import os
import subprocess

from hooks.claude import register_pre_push_hook


def test_the_settings_are_added_after_existing_ones():
    script = register_pre_push_hook.GIT_SETTINGS_SCRIPT
    command = f". '{script}' data python 3 hello\ngit config get example.key\ngit config get hook.block-unreviewed-push.event"
    environ = {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "example.key",
        "GIT_CONFIG_VALUE_0": "kept",
    }

    result = subprocess.run(
        ["bash", "-c", command],
        env={"PATH": os.environ["PATH"], **environ},
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == "kept\npre-push\n"
