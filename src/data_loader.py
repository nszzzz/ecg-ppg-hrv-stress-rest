"""Load every ECG/PPG measurement in data/raw into memory."""

import csv
import math
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
COLUMNS = {
    "Temps_s": "time_s",
    "Tension_Brute_PPG_V": "ppg_raw_v",
    "BPM_PPG": "ppg_bpm",
    "Enveloppe_Superieure_PPG_V": "ppg_upper_envelope_v",
    "Signal_PPG_V": "ppg_signal_v",
    "ECG_Brut_mV": "ecg_raw_mv",
    "ECG_Filtre_mV": "ecg_filtered_mv",
    "BPM_ECG": "ecg_bpm",
}
REQUIRED = {"Temps_s", "Tension_Brute_PPG_V", "ECG_Brut_mV"}


def _numeric_rows(reader, columns):
    for row in reader:
        if len(row) != len(columns):
            raise ValueError(f"CSV line {reader.line_num}: expected {len(columns)} fields, got {len(row)}")
        values = []
        for column, token in zip(columns, row):
            if token == "":
                values.append(math.nan)
                continue
            try:
                number = float(token.replace(",", "."))
                if not math.isfinite(number):
                    raise ValueError()
            except ValueError as exc:
                raise ValueError(f"CSV line {reader.line_num}: invalid {column} value {token!r}") from exc
            values.append(number)
        yield values


def load_recording(path: str | Path) -> pd.DataFrame:
    """Return one row per exported timestamp. An empty signal field becomes NaN."""
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=";", strict=True)
        header = next(reader, [])
        if len(set(header)) != len(header):
            raise ValueError(f"{path.name}: duplicate CSV column")
        missing, unknown = REQUIRED - set(header), set(header) - COLUMNS.keys()
        if missing or unknown:
            raise ValueError(f"{path.name}: missing columns {sorted(missing)}, unknown columns {sorted(unknown)}")
        columns = [COLUMNS[name] for name in header]
        try:
            samples = pd.DataFrame.from_records(_numeric_rows(reader, columns), columns=columns)
        except (ValueError, csv.Error) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc

    if samples.empty:
        raise ValueError(f"{path.name}: no sample rows")
    time = samples["time_s"]
    if time.isna().any() or time.iloc[0] < 0 or time.diff().le(0).any():
        raise ValueError(f"{path.name}: elapsed times must be present, nonnegative and strictly increasing")
    samples.index.name = "sample_index"
    return samples


def load_recordings(raw_dir: str | Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    """Return all CSVs in filename order, keyed by their filename stems."""
    directory = Path(raw_dir)
    paths = sorted(path for path in directory.iterdir()
                   if path.is_file() and path.suffix.lower() == ".csv")
    if not paths:
        raise FileNotFoundError(f"No measurement CSV files found in {directory}")
    recordings = {}
    for path in paths:
        if path.stem in recordings:
            raise ValueError(f"Duplicate recording ID in {directory}: {path.stem}")
        recordings[path.stem] = load_recording(path)
    return recordings


def main() -> None:
    recordings = load_recordings()
    for name, samples in recordings.items():
        print(f"{name}: {len(samples):,} rows")
    print(f"Loaded {len(recordings)} recordings.")


if __name__ == "__main__":
    main()
