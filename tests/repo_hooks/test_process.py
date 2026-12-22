import os
import time

import pytest
from process import execute


@pytest.mark.parametrize("background", ["sleep 20 &", "setsid sleep 20 &"])
def test_a_background_process_does_not_delay_the_result(tmp_path, background):
    script = f"{background} echo ready >&2; exit 2"
    started = time.monotonic()

    result = execute(["sh", "-c", script], tmp_path, dict(os.environ), "", timeout=5)

    assert result == (2, "", "ready\n")
    assert time.monotonic() - started < 4


def test_a_background_process_holding_stdin_does_not_stall_a_large_input(tmp_path):
    script = "exec 3<&0; sleep 20 <&3 >/dev/null 2>&1 &"

    result = execute(["sh", "-c", script], tmp_path, dict(os.environ), "x" * 1_000_000, timeout=10)

    assert result == (0, "", "")
