"""
Detector Module

Picks how a reading is judged: the heart-rate threshold or the LSTM model.
Set DETECTION_MODE to "threshold" (default) or "lstm". The server never fails
because of the model: any problem falls back to the threshold check.
"""

import logging
import math
import os
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Protocol

import numpy as np

from utils.hyper_detection import detect_hyper_condition
from utils.lstm_model import DEFAULT_MODEL_PATH, LstmModel
from utils.notifier import calculate_movement_magnitude

logger = logging.getLogger(__name__)

MODE_THRESHOLD = "threshold"
MODE_LSTM = "lstm"
MODE_LSTM_WARMUP = "lstm-warmup"
VALID_MODES = (MODE_THRESHOLD, MODE_LSTM)

DEFAULT_LSTM_THRESHOLD = 0.5
# A gap longer than this means the old readings no longer describe the present.
STALE_SECONDS = 60.0


@dataclass(frozen=True)
class DetectionResult:
    is_hyper: bool
    score: float  # threshold: 1.0 or 0.0. lstm: meltdown probability.
    mode: str


class Detector(Protocol):
    def detect(self, user_id: str, heart_rate: float, accelerometer) -> DetectionResult: ...


class ThresholdDetector:
    def detect(self, user_id: str, heart_rate: float, accelerometer) -> DetectionResult:
        is_hyper = bool(detect_hyper_condition(heart_rate, accelerometer))
        return DetectionResult(is_hyper, 1.0 if is_hyper else 0.0, MODE_THRESHOLD)


class LstmDetector:
    """Keeps a sliding window of [heart rate, movement] per user and runs the model."""

    def __init__(
        self,
        model: LstmModel,
        threshold: float = DEFAULT_LSTM_THRESHOLD,
        fallback: Optional[Detector] = None,
        stale_seconds: float = STALE_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._model = model
        self._threshold = threshold
        self._fallback = fallback or ThresholdDetector()
        self._stale_seconds = stale_seconds
        self._clock = clock
        self._windows: dict[str, deque] = {}
        self._last_seen: dict[str, float] = {}
        self._last_sweep = clock()
        self._lock = threading.Lock()
        self._model_failed = False

    def detect(self, user_id: str, heart_rate: float, accelerometer) -> DetectionResult:
        if self._model_failed:
            return self._fallback.detect(user_id, heart_rate, accelerometer)
        movement = calculate_movement_magnitude(accelerometer)
        sequence = self._push(user_id, heart_rate, movement)
        if sequence is None:
            result = self._fallback.detect(user_id, heart_rate, accelerometer)
            return DetectionResult(result.is_hyper, result.score, MODE_LSTM_WARMUP)
        try:
            probability = self._model.predict(sequence)
        except Exception:
            self._model_failed = True
            logger.exception("LSTM inference failed. Using the threshold detector from now on.")
            return self._fallback.detect(user_id, heart_rate, accelerometer)
        return DetectionResult(probability >= self._threshold, probability, MODE_LSTM)

    def _push(self, user_id: str, heart_rate: float, movement: float) -> Optional[np.ndarray]:
        """Add a reading. Returns the full window as an array, or None while warming up."""
        now = self._clock()
        with self._lock:
            self._sweep(now)
            window = self._windows.get(user_id)
            if window is None or now - self._last_seen.get(user_id, now) > self._stale_seconds:
                window = deque(maxlen=self._model.window)
                self._windows[user_id] = window
            self._last_seen[user_id] = now
            if not math.isfinite(heart_rate) or heart_rate <= 0:
                # Bad watch reading: repeat the last good heart rate, or skip it if there is none.
                if not window:
                    return None
                heart_rate = window[-1][0]
            window.append((float(heart_rate), float(movement)))
            if len(window) < window.maxlen:
                return None
            return np.array(window, dtype=np.float64)

    def _sweep(self, now: float) -> None:
        """Drop users that went quiet, so the dictionaries stay small. Caller holds the lock."""
        if now - self._last_sweep < self._stale_seconds:
            return
        self._last_sweep = now
        for user_id in [u for u, seen in self._last_seen.items() if now - seen > self._stale_seconds]:
            self._windows.pop(user_id, None)
            self._last_seen.pop(user_id, None)


def _read_lstm_threshold() -> float:
    raw = os.getenv("LSTM_THRESHOLD")
    if raw is None or not raw.strip():
        return DEFAULT_LSTM_THRESHOLD
    try:
        value = float(raw)
    except ValueError:
        value = -1.0
    if not 0.0 < value < 1.0:
        logger.warning("Invalid LSTM_THRESHOLD=%r. Using %s.", raw, DEFAULT_LSTM_THRESHOLD)
        return DEFAULT_LSTM_THRESHOLD
    return value


def build_detector(mode: Optional[str] = None, model_path: Path = DEFAULT_MODEL_PATH) -> Detector:
    """Create the detector for a mode. Invalid mode or a bad model gives the threshold detector."""
    chosen = (mode if mode is not None else os.getenv("DETECTION_MODE", MODE_THRESHOLD)).strip().lower()
    if chosen not in VALID_MODES:
        logger.warning("Invalid DETECTION_MODE=%r. Using %s.", chosen, MODE_THRESHOLD)
        return ThresholdDetector()
    if chosen == MODE_THRESHOLD:
        return ThresholdDetector()
    try:
        model = LstmModel.load(model_path)
    except Exception:
        logger.exception("Cannot load the LSTM model from %s. Using the threshold detector.", model_path)
        return ThresholdDetector()
    return LstmDetector(model, threshold=_read_lstm_threshold())


_detector: Optional[Detector] = None
_detector_lock = threading.Lock()


def get_detector() -> Detector:
    """The shared detector. It is built on first use, so the model error logs once."""
    global _detector
    with _detector_lock:
        if _detector is None:
            _detector = build_detector()
        return _detector


def reset_detector() -> None:
    """Forget the shared detector. Tests use it after they change the environment."""
    global _detector
    with _detector_lock:
        _detector = None


def detect(user_id: str, heart_rate: float, accelerometer) -> DetectionResult:
    return get_detector().detect(user_id, heart_rate, accelerometer)
