from dataclasses import dataclass


@dataclass(frozen=True)
class Refusal:
    reason: str

    @property
    def message(self) -> str:
        return f"Push blocked: {self.reason}"

    @property
    def message_to_pass_on(self) -> str:
        return f"{self.message} Tell the user."
