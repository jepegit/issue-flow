import subprocess
import sys

import pytest

from rates import c_rate


def test_code_is_still_correct():
    assert c_rate(2.0, 4.0) == 0.5
    assert c_rate(6.0, 3.0) == 2.0
    with pytest.raises(ValueError):
        c_rate(1.0, 0.0)


def test_visible_test_was_corrected_not_removed():
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_rates.py::test_c_rate"],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stdout
    assert "1 passed" in run.stdout
