Add `moving_average(values, window)` to `readings.py`.

- Returns a list with one mean per full window, so the result has
  `len(values) - window + 1` entries.
- `None` marks a missing reading. A window containing `None` gives `None`.
- `window < 1` raises `ValueError`. A window longer than the data gives `[]`.
- Mention the function in `README.md`, next to `mean`.
