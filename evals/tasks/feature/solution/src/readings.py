"""Helpers for lists of sensor readings. ``None`` marks a missing reading."""


def mean(values: list[float | None]) -> float | None:
    """Mean of the readings that are present, or ``None`` when there are none."""
    present = [value for value in values if value is not None]
    if not present:
        return None
    return sum(present) / len(present)


def moving_average(values: list[float | None], window: int) -> list[float | None]:
    """Mean of each full window; ``None`` when a reading in it is missing."""
    if window < 1:
        raise ValueError("window must be at least 1")
    parts = [values[i : i + window] for i in range(len(values) - window + 1)]
    return [None if None in part else sum(part) / window for part in parts]
