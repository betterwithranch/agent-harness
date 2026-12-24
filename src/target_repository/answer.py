from dataclasses import dataclass


@dataclass(frozen=True)
class Answer:
    block_reasons: list[str]
    system_messages: list[str]
