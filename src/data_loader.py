"""Load every ECG/PPG measurement in data/raw into memory."""

import csv
import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from .validation import recording_report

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


def recording_paths(raw_dir):
    directory = Path(raw_dir)
    paths = sorted(path for path in directory.iterdir()
                   if path.is_file() and path.suffix.lower() == ".csv")
    if not paths:
        raise FileNotFoundError(f"No measurement CSV files found in {directory}")
    if len({path.stem for path in paths}) != len(paths):
        raise ValueError("Duplicate recording ID in raw directory")
    return paths


def load_recordings(raw_dir: str | Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    """Return all CSVs in filename order, keyed by their filename stems."""
    return {path.stem: load_recording(path) for path in recording_paths(raw_dir)}


def validate_directory(raw_dir, destination):
    results = {}
    paths = recording_paths(raw_dir)
    for path in paths:
        try:
            sidecar = path.with_suffix(".metadata.json")
            metadata = json.loads(sidecar.read_text(encoding="utf-8-sig")) if sidecar.exists() else None
            results[path.stem] = recording_report(load_recording(path), metadata)
        except (ValueError, OSError) as exc:
            results[path.stem] = {"error": str(exc)}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_text(json.dumps(results, indent=2, allow_nan=False), encoding="utf-8")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return results


def main() -> None:
    destination = RAW_DIR.parents[1] / "reports" / "quality_control" / "intake.json"
    results = validate_directory(RAW_DIR, destination)
    for name, r in results.items():
        if "error" in r:
            print(f"{name}: BLOCKED | {r['error']}")
            continue
        print(f"{name}: {r['rows']:,} rows | {r['first_s']:g} to {r['last_s']:g} s | "
              f"span {r['span_s']:g} s | export {r['export_grid_hz']:g} Hz | {len(r['gaps'])} gaps")
        for ch, info in r["channels"].items():
            print(f"  {ch.upper()}: {info['present_rows']} present, last sample {info['last_present_s']} s"
                  f" | native rate: {r['native_hz'][ch] or 'unknown'} Hz")
        for phase, channels in r["phases"].items():
            print(f"  {phase}: " + " | ".join(f"{ch.upper()} {v['present']}/{v['expected']}"
                                               for ch, v in channels.items()))
        if not r["phases"]:
            print(r["phase_status"])
    print(f"Report: {destination}")
    if any("error" in r or not r["phases"] for r in results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
