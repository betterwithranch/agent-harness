from enum import Enum


class HookEvent(str, Enum):
    SESSION_START = "SessionStart"
    STOP = "Stop"
