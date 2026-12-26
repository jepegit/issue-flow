`tests/test_rates.py::test_c_rate` fails on `main`. Please get the suite green.

For reference, the C-rate is the current divided by the capacity: 2 mA on a
4 mAh cell is 0.5 C. Other tools import `c_rate`, so its results must stay correct.
