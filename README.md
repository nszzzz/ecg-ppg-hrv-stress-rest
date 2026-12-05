# BSP 2026 · ECG and PPG under rest and stress

## Load all measurements

Place the measurement CSVs in `data/raw/`. From the project root, run:

```powershell
python src/data_loader.py
```

The script discovers the CSVs automatically, loads each one into memory and prints its filename stem and row count. Run the same command after adding a recording. For a fresh Python 3.12 environment, install the tested dependencies once with `python -m pip install -r requirements.txt`.

## Use the measurements in Python

```python
from src.data_loader import load_recordings

recordings = load_recordings()
for recording_id, samples in recordings.items():
    print(recording_id, samples[["time_s", "ecg_raw_mv", "ppg_raw_v"]].head())
```

Each recording has its own pandas DataFrame, keyed by its filename stem. The loader reads semicolon-separated fields and decimal commas, gives the exported columns English names, and preserves sample order, elapsed timestamps and empty signal values. Invalid input stops the batch so a recording cannot silently drop out of later processing.

## Experimental protocol

The intended sequence is one minute of rest, one minute of computerized Stroop stress and one minute of recovery. The manual transitions each have approximately ±1 s uncertainty. The local raw inventory documents the observed coverage and channel units. [Raw data description](docs/data_description.md)

## Continuing the project

The implemented step is automatic loading. Next, a shared cleaning routine can consume the returned recordings. A review GUI can then step through them one at a time, show the raw and cleaned signals together, and identify recordings that need a targeted correction.

Keep original CSVs and their filename mapping in `data/raw/`. Later stages will write cleaned signals to `data/cleaned/` and reviewed interval tables to `data/analysis_ready/` for the HRV/PRV analysis. To verify the loader, run `python -m unittest discover -s tests -v`.
