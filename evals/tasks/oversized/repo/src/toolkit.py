"""Store readings in a CSV file."""

import csv
from pathlib import Path


def save(path: Path, rows: list[dict]) -> None:
    """Write ``rows`` to ``path``."""
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
