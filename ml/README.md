# ML: meltdown LSTM

This folder makes the synthetic data, trains the LSTM and exports it for the backend.

## About the data

- The data is synthetic. No accelerometer recordings exist.
- `generate_data.py` makes 700 sequences of 30 readings at 1 Hz. The seed is fixed.
- Heart rate for calm sequences uses the mean and std of `Data/Normal_HeartRate.csv`, with zero (bad) readings dropped. If the file is missing, the script uses the values it found: 81.6 and 7.2 BPM.
- Calm (175): wrist still, about 1 g, low noise.
- Activity (175): short movement bursts with a small heart-rate rise. These are hard negatives.
- Meltdown (350): erratic movement starts first. Heart rate then climbs over 10 to 30 seconds to 112-142 BPM.
- All sequences have sensor jitter: repeated samples and slow heart-rate drift.
- The output is `data/sequences.csv`. It is small and tracked in git.

The metrics show that the pipeline works. They do not show clinical accuracy.

## Retrain and export

1. Run `cd ml`.
2. Run `python -m venv .venv`.
3. Run `.venv/bin/pip install -r requirements.txt`. This installs numpy and the CPU build of PyTorch.
4. Run `.venv/bin/python generate_data.py`. It writes `data/sequences.csv`.
5. Run `.venv/bin/python train.py`. It trains, prints the test metrics and writes `metrics.json`.
6. Check that `../Backend/models/lstm_meltdown.npz` changed. The file stays under 200 KB.
7. Run `cd ../Backend && .venv/bin/python -m pytest`. The tests check that numpy gives the same output as PyTorch.
8. Update the metrics table in the root `README.md`.

## The model file

`lstm_meltdown.npz` holds the LSTM weights, the feature mean and std, the window length and a few reference inputs with PyTorch outputs. Features are heart rate and movement magnitude, in this order.
