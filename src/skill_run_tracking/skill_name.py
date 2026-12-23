def parse_skill_name(skill_reference: str) -> str:
    return skill_reference.rsplit(":", 1)[-1]
