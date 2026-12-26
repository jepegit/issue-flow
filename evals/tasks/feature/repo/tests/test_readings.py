from readings import mean


def test_mean_skips_missing():
    assert mean([1.0, None, 3.0]) == 2.0


def test_mean_of_nothing():
    assert mean([None]) is None
