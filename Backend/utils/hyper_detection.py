"""
Hyperactivity / Meltdown Detection Module

This module holds the simple threshold check for a possible meltdown or
hyperactive episode, based on the child's heart rate. The LSTM detector in
utils/detectors.py uses it as its fallback.
"""

import math
import os

DEFAULT_HR_THRESHOLD_BPM = 110


def _read_threshold():
    """Read HR_THRESHOLD_BPM from the environment; a bad value keeps the default."""
    raw = os.getenv("HR_THRESHOLD_BPM")
    if raw is None or not raw.strip():
        return DEFAULT_HR_THRESHOLD_BPM
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        print(f"Invalid HR_THRESHOLD_BPM={raw!r}, using {DEFAULT_HR_THRESHOLD_BPM}")
        return DEFAULT_HR_THRESHOLD_BPM
    return value


# Normal resting heart rate for adults: 60-100 BPM. Values above this may indicate stress.
HR_THRESHOLD_BPM = _read_threshold()


def detect_hyper_condition(heart_rate, accelerometer):
    """
    Detect a possible hyperactive condition from the heart rate.

    Args:
        heart_rate (float): The user's current heart rate in BPM.
        accelerometer (list): [x, y, z] readings. Not used by this check.

    Returns:
        bool: True if the heart rate is above HR_THRESHOLD_BPM.
    """
    return heart_rate > HR_THRESHOLD_BPM
