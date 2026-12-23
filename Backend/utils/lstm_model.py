"""
Numpy LSTM inference.

Runs one LSTM layer, a dense layer and a sigmoid. The weights come from
ml/train.py, so the backend needs no TensorFlow or PyTorch.
"""

from pathlib import Path

import numpy as np

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "lstm_meltdown.npz"


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


class LstmModel:
    """Loaded weights plus the feature normalization and window length."""

    def __init__(self, arrays: dict[str, np.ndarray]) -> None:
        self.w_ih = arrays["w_ih"].astype(np.float64)
        self.w_hh = arrays["w_hh"].astype(np.float64)
        self.bias = arrays["bias"].astype(np.float64)
        self.w_out = arrays["w_out"].astype(np.float64)
        self.b_out = float(arrays["b_out"].reshape(-1)[0])
        self.feature_mean = arrays["feature_mean"].astype(np.float64)
        self.feature_std = arrays["feature_std"].astype(np.float64)
        self.window = int(arrays["window"])
        self.hidden = self.w_hh.shape[1]
        self.n_features = self.w_ih.shape[1]
        if self.feature_mean.shape != (self.n_features,) or self.feature_std.shape != (self.n_features,):
            raise ValueError("Normalization size does not match the feature count")
        if self.window < 1:
            raise ValueError("Window length must be positive")

    @classmethod
    def load(cls, path: Path = DEFAULT_MODEL_PATH) -> "LstmModel":
        with np.load(path, allow_pickle=False) as archive:
            return cls({name: archive[name] for name in archive.files})

    def predict(self, sequence: np.ndarray) -> float:
        """Probability of a meltdown for raw features of shape (time, n_features)."""
        seq = np.asarray(sequence, dtype=np.float64)
        if seq.ndim != 2 or seq.shape[1] != self.n_features:
            raise ValueError(f"Expected shape (time, {self.n_features}), got {seq.shape}")
        seq = (seq - self.feature_mean) / self.feature_std
        h = np.zeros(self.hidden)
        c = np.zeros(self.hidden)
        for x in seq:
            gates = self.w_ih @ x + self.w_hh @ h + self.bias
            i, f, g, o = np.split(gates, 4)
            c = _sigmoid(f) * c + _sigmoid(i) * np.tanh(g)
            h = _sigmoid(o) * np.tanh(c)
        return float(_sigmoid(self.w_out @ h + self.b_out))
