import pytest

from durations import parse_duration


def test_single_unit():
    assert parse_duration("2h") == 7200
    assert parse_duration("45s") == 45


def test_not_a_duration():
    with pytest.raises(ValueError):
        parse_duration("abc")
