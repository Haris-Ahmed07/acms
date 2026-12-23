"""Detector tests: mode choice, fallbacks, warmup, stale windows and the numpy LSTM."""

import logging
import os
import sys
from pathlib import Path

import numpy as np
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR.parent / "ml"))

from utils import detectors  # noqa: E402
from utils.lstm_model import DEFAULT_MODEL_PATH, LstmModel  # noqa: E402
import generate_data  # noqa: E402

HR_MEAN, HR_STD = generate_data.FALLBACK_NORMAL_HR


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def synthetic(kind, seed):
    rng = np.random.default_rng(seed)
    hr, accel = generate_data.make_sequence(rng, kind, HR_MEAN, HR_STD)
    return hr, accel


def feed(detector, user, kind, seed):
    hr, accel = synthetic(kind, seed)
    results = [detector.detect(user, float(h), a.tolist()) for h, a in zip(hr, accel)]
    return results


@pytest.fixture(scope="module")
def model():
    return LstmModel.load(DEFAULT_MODEL_PATH)


def test_model_file_exists_and_is_small():
    assert DEFAULT_MODEL_PATH.is_file()
    assert DEFAULT_MODEL_PATH.stat().st_size < 200 * 1024


def test_numpy_forward_matches_training_framework(model):
    with np.load(DEFAULT_MODEL_PATH) as archive:
        inputs, expected = archive["ref_inputs"], archive["ref_probs"]
    assert len(inputs) >= 3
    got = np.array([model.predict(seq) for seq in inputs])
    np.testing.assert_allclose(got, expected, atol=1e-4)


def test_default_mode_is_threshold(monkeypatch):
    monkeypatch.delenv("DETECTION_MODE", raising=False)
    assert isinstance(detectors.build_detector(), detectors.ThresholdDetector)


def test_threshold_detector_result():
    detector = detectors.ThresholdDetector()
    high = detector.detect("u", 130, [0, 0, 1])
    low = detector.detect("u", 80, [0, 0, 1])
    assert (high.is_hyper, high.mode) == (True, "threshold")
    assert (low.is_hyper, low.score) == (False, 0.0)


def test_invalid_mode_warns_and_uses_threshold(caplog):
    with caplog.at_level(logging.WARNING):
        detector = detectors.build_detector("banana")
    assert isinstance(detector, detectors.ThresholdDetector)
    assert "DETECTION_MODE" in caplog.text


def test_lstm_mode_loads_model(monkeypatch):
    monkeypatch.setenv("DETECTION_MODE", "lstm")
    assert isinstance(detectors.build_detector(), detectors.LstmDetector)


def test_missing_model_falls_back_and_logs_error(tmp_path, caplog):
    with caplog.at_level(logging.ERROR):
        detector = detectors.build_detector("lstm", tmp_path / "nope.npz")
    assert isinstance(detector, detectors.ThresholdDetector)
    assert "Cannot load the LSTM model" in caplog.text


def test_broken_model_falls_back(tmp_path):
    broken = tmp_path / "broken.npz"
    broken.write_bytes(b"not a model")
    assert isinstance(detectors.build_detector("lstm", broken), detectors.ThresholdDetector)


def test_shared_detector_is_built_once(monkeypatch):
    monkeypatch.setenv("DETECTION_MODE", "threshold")
    detectors.reset_detector()
    assert detectors.get_detector() is detectors.get_detector()
    detectors.reset_detector()


def test_warmup_uses_threshold_until_window_is_full(model):
    detector = detectors.LstmDetector(model)
    for _ in range(model.window - 1):
        result = detector.detect("u", 130, [0, 0, 1])
        assert result.mode == "lstm-warmup"
        assert result.is_hyper is True  # threshold result: 130 > 110
    assert detector.detect("u", 130, [0, 0, 1]).mode == "lstm"


def test_stale_window_resets(model):
    clock = FakeClock()
    detector = detectors.LstmDetector(model, clock=clock)
    for _ in range(model.window):
        detector.detect("u", 80, [0, 0, 1])
    assert detector.detect("u", 80, [0, 0, 1]).mode == "lstm"
    clock.now += 61
    assert detector.detect("u", 80, [0, 0, 1]).mode == "lstm-warmup"


def test_windows_are_per_user(model):
    detector = detectors.LstmDetector(model)
    for _ in range(model.window):
        detector.detect("a", 80, [0, 0, 1])
    assert detector.detect("b", 80, [0, 0, 1]).mode == "lstm-warmup"


def test_bad_heart_rate_does_not_break_window(model):
    detector = detectors.LstmDetector(model)
    assert detector.detect("u", 0, [0, 0, 1]).mode == "lstm-warmup"
    for _ in range(model.window):
        result = detector.detect("u", 0 if _ == 5 else 80, [0, 0, 1])
    assert result.mode == "lstm"


def test_inference_error_falls_back(model, caplog):
    class Broken:
        window = 2

        def predict(self, _):
            raise RuntimeError("boom")

    detector = detectors.LstmDetector(Broken())
    with caplog.at_level(logging.ERROR):
        results = [detector.detect("u", 130, [0, 0, 1]) for _ in range(4)]
    assert all(r.mode in ("lstm-warmup", "threshold") and r.is_hyper for r in results)
    assert caplog.text.count("LSTM inference failed") == 1


@pytest.mark.parametrize("seed", range(900, 906))
def test_flags_synthetic_meltdown(model, seed):
    final = feed(detectors.LstmDetector(model), "u", "meltdown", seed)[-1]
    assert final.mode == "lstm"
    assert final.is_hyper, final.score


@pytest.mark.parametrize("kind", ["calm", "activity"])
@pytest.mark.parametrize("seed", range(900, 906))
def test_does_not_flag_calm_or_activity(model, kind, seed):
    final = feed(detectors.LstmDetector(model), "u", kind, seed)[-1]
    assert final.mode == "lstm"
    assert not final.is_hyper, final.score
