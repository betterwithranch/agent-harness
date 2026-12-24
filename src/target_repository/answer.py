from dataclasses import dataclass, field

from target_repository.hook_event import HookEvent
from target_repository.hook_result import HookResult


@dataclass(frozen=True)
class Answer:
    block_reasons: list[str] = field(default_factory=list)
    system_messages: list[str] = field(default_factory=list)
    contexts: list[str] = field(default_factory=list)

    def add(self, event: HookEvent, result: HookResult, source: str) -> None:
        blocked = self.block_reasons if event.can_block else self.system_messages
        plain_output = result.plain_output if event.takes_plain_output_as_context else None
        for texts, text in (
            (blocked, result.block_reason),
            (self.system_messages, result.system_message),
            (self.contexts, result.additional_context),
            (self.contexts, plain_output),
        ):
            if text is not None:
                texts.append(f"{source}:\n{text}")
