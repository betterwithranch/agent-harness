from dataclasses import dataclass, field


@dataclass(frozen=True)
class Answer:
    block_reasons: list[str] = field(default_factory=list)
    system_messages: list[str] = field(default_factory=list)
    additional_contexts: list[str] = field(default_factory=list)

    def merge(self, other: "Answer") -> "Answer":
        return Answer(
            block_reasons=self.block_reasons + other.block_reasons,
            system_messages=self.system_messages + other.system_messages,
            additional_contexts=self.additional_contexts + other.additional_contexts,
        )
