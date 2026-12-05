# BSP 2026 · ECG and PPG under rest and stress

## Automatically clean all measurements

From the project root, run:

```powershell
python -m pip install -r requirements.txt
python -m src.preprocessing
```

The second command loads every measurement, filters the two raw waveforms independently and saves one review CSV per recording in `data/cleaned/automatic/`. Run it directly after adding a new raw CSV. A rerun regenerates the automatic files. Keep any later manual decisions separately.

Each output includes the original numeric channels, recording ID, sample index, elapsed time, export grid rate and two new columns, `ecg_clean_mv` and `ppg_clean_v`. The time axis and raw signals allow direct comparison in a future GUI. `ecg_status` and `ppg_status` distinguish filtered interiors, filter edges, missing inputs and runs too short to filter. All files carry a method version and an initial review status of `unreviewed`. [Filter settings and validation](docs/automatic_cleaning.md)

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

Automatic loading and cleaning are implemented. The next step is a review GUI that reads the automatic CSVs, shows raw and cleaned signals together and records which measurements need a targeted correction.

Keep original CSVs and their filename mapping in `data/raw/`. A later stage will write reviewed interval tables to `data/analysis_ready/` for the HRV/PRV analysis. To verify loading and cleaning, run `python -m unittest discover -s tests -v`.
