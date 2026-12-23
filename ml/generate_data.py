"""Generate synthetic labeled sequences for the meltdown detector.

Each sequence is WINDOW readings at 1 Hz: heart rate (BPM) and accelerometer x, y, z (g).
Classes: calm (0), activity burst (0, hard negative), meltdown (1).
The data is synthetic. No accelerometer recordings exist, so movement is modelled.
"""

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

SEED = 21016
WINDOW = 30
N_CALM = 175
N_ACTIVITY = 175
N_MELTDOWN = 350

ROOT = Path(__file__).resolve().parent
DEFAULT_NORMAL_CSV = ROOT.parent.parent / "Data" / "Normal_HeartRate.csv"
DEFAULT_OUT = ROOT / "data" / "sequences.csv"
# Used when the real CSV is not available. These are the values computed from it.
FALLBACK_NORMAL_HR = (81.6, 7.2)

HR_MIN, HR_MAX = 45.0, 190.0
ACCEL_NOISE_CALM = 0.02


def normal_hr_stats(csv_path: Path) -> tuple[float, float]:
    """Mean and std of the real normal heart rate, zeros (bad readings) dropped."""
    if not csv_path.is_file():
        return FALLBACK_NORMAL_HR
    with csv_path.open(newline="") as handle:
        values = [float(row["heart_rate"]) for row in csv.DictReader(handle)]
    good = np.array([v for v in values if v > 0])
    return float(good.mean()), float(good.std())


def gravity_vector(rng: np.random.Generator) -> np.ndarray:
    """A random wrist orientation: a unit vector of 1 g."""
    vec = rng.normal(size=3)
    return vec / np.linalg.norm(vec)


def smooth_noise(rng: np.random.Generator, length: int, sd: float, rho: float = 0.8) -> np.ndarray:
    """AR(1) noise, so the baseline heart rate drifts slowly instead of jumping."""
    out = np.zeros(length)
    out[0] = rng.normal(0, sd)
    scale = sd * math.sqrt(1 - rho**2)
    for i in range(1, length):
        out[i] = rho * out[i - 1] + rng.normal(0, scale)
    return out


def calm_baseline(rng, hr_mean: float, hr_std: float):
    base = rng.normal(hr_mean, hr_std * 0.6)
    hr = base + smooth_noise(rng, WINDOW, hr_std * 0.6) + rng.normal(0, 0.8, WINDOW)
    accel = gravity_vector(rng) + rng.normal(0, ACCEL_NOISE_CALM, (WINDOW, 3))
    return hr, accel


def add_activity_bursts(rng, hr, accel, count: int):
    """Short movement spikes with a mild heart rate rise that fades."""
    for _ in range(count):
        start = int(rng.integers(0, WINDOW - 3))
        length = int(rng.integers(3, 9))
        sd = rng.uniform(0.3, 0.9)
        end = min(WINDOW, start + length)
        accel[start:end] += rng.normal(0, sd, (end - start, 3))
        rise = rng.uniform(5, 18)
        for t in range(start, WINDOW):
            lag = t - start
            gain = min(1.0, (lag + 1) / 4)
            decay = math.exp(-max(0, t - end) / 8)
            hr[t] += rise * gain * decay


def add_meltdown(rng, hr, accel):
    """Movement turns erratic first, then heart rate climbs over 10 to 30 s."""
    onset = int(rng.integers(0, 11))
    lag = int(rng.integers(2, 8))
    ramp = int(rng.integers(10, 26))
    peak = rng.uniform(112, 142)
    hr_start = hr[min(WINDOW - 1, onset + lag)]
    sd = rng.uniform(0.5, 1.4)
    for t in range(onset, WINDOW):
        # Erratic bursts with short pauses, not a constant shake.
        intensity = 1.0 if rng.random() > 0.2 else 0.25
        accel[t] += rng.normal(0, sd * intensity, 3)
    for t in range(onset + lag, WINDOW):
        progress = min(1.0, (t - onset - lag + 1) / ramp)
        target = hr_start + (peak - hr_start) * progress
        hr[t] = target + rng.normal(0, 1.5)


def add_sensor_jitter(rng, hr, accel):
    """Dropped samples are repeated from the previous reading; HR sometimes lags."""
    for t in range(1, WINDOW):
        if rng.random() < 0.05:
            hr[t] = hr[t - 1]
        if rng.random() < 0.03:
            accel[t] = accel[t - 1]
    accel += rng.normal(0, 0.01, accel.shape)


def make_sequence(rng, kind: str, hr_mean: float, hr_std: float):
    hr, accel = calm_baseline(rng, hr_mean, hr_std)
    if kind == "activity":
        add_activity_bursts(rng, hr, accel, int(rng.integers(1, 4)))
    elif kind == "meltdown":
        if rng.random() < 0.3:
            add_activity_bursts(rng, hr, accel, 1)
        add_meltdown(rng, hr, accel)
    add_sensor_jitter(rng, hr, accel)
    return np.clip(hr, HR_MIN, HR_MAX), accel


def generate(out_path: Path, normal_csv: Path) -> dict:
    rng = np.random.default_rng(SEED)
    hr_mean, hr_std = normal_hr_stats(normal_csv)
    plan = ["calm"] * N_CALM + ["activity"] * N_ACTIVITY + ["meltdown"] * N_MELTDOWN
    order = rng.permutation(len(plan))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["seq_id", "t", "heart_rate", "acc_x", "acc_y", "acc_z", "label", "kind"])
        for seq_id, idx in enumerate(order):
            kind = plan[idx]
            hr, accel = make_sequence(rng, kind, hr_mean, hr_std)
            label = int(kind == "meltdown")
            for t in range(WINDOW):
                writer.writerow(
                    [seq_id, t, f"{hr[t]:.1f}", *(f"{a:.3f}" for a in accel[t]), label, kind]
                )
    return {"sequences": len(plan), "window": WINDOW, "normal_hr_mean": hr_mean, "normal_hr_std": hr_std}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--normal-csv", type=Path, default=DEFAULT_NORMAL_CSV)
    args = parser.parse_args()
    print(json.dumps(generate(args.out, args.normal_csv)))


if __name__ == "__main__":
    main()
