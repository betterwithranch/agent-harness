from dataclasses import dataclass, field


@dataclass(frozen=True)
class Answer:
    block_reasons: list[str] = field(default_factory=list)
    system_messages: list[str] = field(default_factory=list)
    contexts: list[str] = field(default_factory=list)
