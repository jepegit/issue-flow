"""Merge tables of battery cells."""


def merge_cells(old: list[dict], new: list[dict]) -> list[dict]:
    """Return the rows of both tables, old rows first. Duplicates are kept."""
    return [*old, *new]
