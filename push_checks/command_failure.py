from dataclasses import dataclass


@dataclass(frozen=True)
class CommandFailure:
    command: str
    status: int

    @property
    def message(self) -> str:
        return f"`{self.command}` exited with status {self.status}"
