import json
from pathlib import Path

REPOSITORY = Path(__file__).parents[1]


def read_loaded_skill_text(history: Path) -> str:
    messages = [json.loads(line) for line in history.read_text().splitlines()]
    skill_message = next(message for message in messages if message.get("isMeta"))
    return skill_message["message"]["content"][0]["text"].partition("\n\n")[2]


def test_replayed_walk_throughs_hold_the_current_skill_text():
    skill = (REPOSITORY / "skills/walk-through/SKILL.md").read_text()
    current_text = skill.split("---\n", 2)[2].strip()
    histories = {
        history.parent.name: history
        for history in (REPOSITORY / "evals/walk-through").glob("*/history.jsonl")
        if history.parent.name != "list-from-conversation"
    }

    loaded_texts = {case: read_loaded_skill_text(history) for case, history in histories.items()}

    assert loaded_texts == dict.fromkeys(histories, current_text)
