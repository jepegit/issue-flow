from cells import merge_cells


def test_rows_from_both_tables():
    assert len(merge_cells([{"id": "A1"}], [{"id": "A2"}])) == 2
