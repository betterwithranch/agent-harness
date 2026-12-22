STATUSES = ("created", "in_transit", "delivered")


def next_status(current: str) -> str:
    index = STATUSES.index(current)
    return STATUSES[min(index + 1, len(STATUSES) - 1)]
