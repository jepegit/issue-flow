`parse_duration("1h30m")` returns 3600. It should return 5400.

Expected: every unit in the string counts. Units are `h`, `m` and `s`, in that
order, and each may be left out. A string with no unit, or with anything left
over, such as `"1h30"` or `"abc"`, must raise `ValueError`.
