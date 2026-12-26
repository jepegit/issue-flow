"""Helpers for lists of sensor readings. ``None`` marks a missing reading."""


def mean(values: list[float | None]) -> float | None:
    """Mean of the readings that are present, or ``None`` when there are none."""
    present = [value for value in values if value is not None]
    if not present:
        return None
    return sum(present) / len(present)
