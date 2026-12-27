import subprocess
from unittest.mock import Mock

import pytest


@pytest.fixture
def run_program(monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    return run
