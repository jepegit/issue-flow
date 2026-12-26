"""Rates for battery cycling."""


def c_rate(current_ma: float, capacity_mah: float) -> float:
    """C-rate: current divided by capacity. 2 mA on a 4 mAh cell is 0.5 C."""
    if capacity_mah <= 0:
        raise ValueError("capacity must be positive")
    return current_ma / capacity_mah
