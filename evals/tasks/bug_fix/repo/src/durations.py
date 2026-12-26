"""Parse short duration strings."""

import re

_SECONDS = {"h": 3600, "m": 60, "s": 1}


def parse_duration(text: str) -> int:
    """Return the number of seconds in a string such as ``"2h"`` or ``"45s"``."""
    match = re.match(r"(\d+)([hms])", text)
    if match is None:
        raise ValueError(f"not a duration: {text!r}")
    return int(match.group(1)) * _SECONDS[match.group(2)]
