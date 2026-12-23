from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    name: str

    @classmethod
    def from_reference(cls, reference: str) -> "Skill":
        return cls(reference.rsplit(":", 1)[-1])
