def strip_plugin_prefix(skill: str) -> str:
    return skill.rsplit(":", 1)[-1]
