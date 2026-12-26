from toolkit import save


def test_save(tmp_path):
    save(tmp_path / "a.csv", [{"x": 1}])
    assert (tmp_path / "a.csv").read_text() == "x\n1\n"
