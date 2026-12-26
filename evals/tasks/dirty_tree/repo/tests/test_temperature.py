from temperature import to_celsius


def test_colder_is_lower():
    assert to_celsius(100.0) < to_celsius(200.0)
