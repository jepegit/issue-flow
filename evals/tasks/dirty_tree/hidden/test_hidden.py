import pytest

from temperature import to_celsius


def test_offset():
    assert to_celsius(273.15) == pytest.approx(0.0)
    assert to_celsius(0.0) == pytest.approx(-273.15)
