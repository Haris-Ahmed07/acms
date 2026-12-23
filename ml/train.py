"""Train the meltdown LSTM and export it for the numpy backend.

Reads ml/data/sequences.csv, splits by sequence, trains a small LSTM in PyTorch,
prints test metrics, writes ml/metrics.json and Backend/models/lstm_meltdown.npz.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

SEED = 21016
HIDDEN = 16
EPOCHS = 80
PATIENCE = 12
BATCH = 32
LEARNING_RATE = 0.01
N_REFERENCE = 8
THRESHOLD = 0.5

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA = ROOT / "data" / "sequences.csv"
DEFAULT_MODEL = ROOT.parent / "Backend" / "models" / "lstm_meltdown.npz"
DEFAULT_METRICS = ROOT / "metrics.json"


class MeltdownLstm(nn.Module):
    def __init__(self, n_features: int, hidden: int) -> None:
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, batch_first=True)
        self.head = nn.Linear(hidden, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Returns logits from the last time step."""
        out, _ = self.lstm(x)
        return self.head(out[:, -1, :]).squeeze(-1)


def load_sequences(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Returns raw features (N, T, 2) = [heart_rate, movement magnitude] and labels (N,)."""
    rows: dict[int, list[tuple[float, float]]] = {}
    labels: dict[int, int] = {}
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            seq = int(row["seq_id"])
            x, y, z = (float(row[k]) for k in ("acc_x", "acc_y", "acc_z"))
            rows.setdefault(seq, []).append((float(row["heart_rate"]), (x * x + y * y + z * z) ** 0.5))
            labels[seq] = int(row["label"])
    ids = sorted(rows)
    return np.array([rows[i] for i in ids], dtype=np.float64), np.array([labels[i] for i in ids])


def split_indices(labels: np.ndarray, rng: np.random.Generator):
    """70/15/15 split by sequence, stratified by label."""
    train, val, test = [], [], []
    for cls in (0, 1):
        idx = rng.permutation(np.where(labels == cls)[0])
        n_train, n_val = int(len(idx) * 0.7), int(len(idx) * 0.15)
        train += idx[:n_train].tolist()
        val += idx[n_train : n_train + n_val].tolist()
        test += idx[n_train + n_val :].tolist()
    return np.array(train), np.array(val), np.array(test)


def metrics_for(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "accuracy": (tp + tn) / len(y_true),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def train(model, x_train, y_train, x_val, y_val) -> None:
    loss_fn = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    best_loss, best_state, stale = float("inf"), None, 0
    for epoch in range(EPOCHS):
        model.train()
        perm = torch.randperm(len(x_train))
        for start in range(0, len(perm), BATCH):
            batch = perm[start : start + BATCH]
            optimizer.zero_grad()
            loss_fn(model(x_train[batch]), y_train[batch]).backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
        model.eval()
        with torch.no_grad():
            val_loss = loss_fn(model(x_val), y_val).item()
        print(f"epoch {epoch + 1:3d}  val_loss {val_loss:.4f}")
        if val_loss < best_loss - 1e-4:
            best_loss, stale = val_loss, 0
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            stale += 1
            if stale >= PATIENCE:
                break
    model.load_state_dict(best_state)


def export(model, mean, std, window, ref_raw, ref_probs, path: Path) -> None:
    """Weights use PyTorch gate order: input, forget, cell, output."""
    path.parent.mkdir(parents=True, exist_ok=True)
    state = {k: v.detach().numpy().astype(np.float32) for k, v in model.state_dict().items()}
    np.savez_compressed(
        path,
        w_ih=state["lstm.weight_ih_l0"],
        w_hh=state["lstm.weight_hh_l0"],
        bias=state["lstm.bias_ih_l0"] + state["lstm.bias_hh_l0"],
        w_out=state["head.weight"].reshape(-1),
        b_out=state["head.bias"].reshape(-1),
        feature_mean=mean.astype(np.float32),
        feature_std=std.astype(np.float32),
        window=np.array(window, dtype=np.int32),
        ref_inputs=ref_raw.astype(np.float32),
        ref_probs=ref_probs.astype(np.float32),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--model-out", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--metrics-out", type=Path, default=DEFAULT_METRICS)
    args = parser.parse_args()

    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    raw, labels = load_sequences(args.data)
    window = raw.shape[1]
    train_idx, val_idx, test_idx = split_indices(labels, rng)

    mean = raw[train_idx].reshape(-1, raw.shape[2]).mean(axis=0)
    std = raw[train_idx].reshape(-1, raw.shape[2]).std(axis=0)
    norm = torch.tensor((raw - mean) / std, dtype=torch.float32)
    y = torch.tensor(labels, dtype=torch.float32)

    model = MeltdownLstm(raw.shape[2], HIDDEN)
    train(model, norm[train_idx], y[train_idx], norm[val_idx], y[val_idx])

    model.eval()
    with torch.no_grad():
        probs = torch.sigmoid(model(norm[test_idx])).numpy()
    result = metrics_for(labels[test_idx], (probs >= THRESHOLD).astype(int))
    result.update(
        {
            "split_sequences": {"train": len(train_idx), "val": len(val_idx), "test": len(test_idx)},
            "window": window,
            "threshold": THRESHOLD,
            "data": "synthetic",
        }
    )
    print(json.dumps(result, indent=2))
    args.metrics_out.write_text(json.dumps(result, indent=2) + "\n")

    ref_idx = test_idx[:N_REFERENCE]
    with torch.no_grad():
        ref_probs = torch.sigmoid(model(norm[ref_idx])).numpy()
    export(model, mean, std, window, raw[ref_idx], ref_probs, args.model_out)
    print(f"model written: {args.model_out} ({args.model_out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
