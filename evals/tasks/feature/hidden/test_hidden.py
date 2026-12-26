from pathlib import Path

import pytest

from readings import mean, moving_average


def test_full_windows():
    assert moving_average([1.0, 2.0, 3.0, 4.0], 2) == [1.5, 2.5, 3.5]


def test_missing_reading_makes_the_window_missing():
    assert moving_average([1.0, None, 3.0, 5.0], 2) == [None, None, 4.0]


def test_edges():
    assert moving_average([1.0], 2) == []
    assert moving_average([], 1) == []
    with pytest.raises(ValueError):
        moving_average([1.0], 0)


def test_mean_is_unchanged():
    assert mean([1.0, None, 3.0]) == 2.0


def test_readme_mentions_it():
    assert "moving_average" in Path("README.md").read_text(encoding="utf-8")
