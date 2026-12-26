import pytest

from rates import c_rate


def test_c_rate():
    assert c_rate(2.0, 4.0) == 2.0


def test_capacity_must_be_positive():
    with pytest.raises(ValueError):
        c_rate(1.0, 0.0)
