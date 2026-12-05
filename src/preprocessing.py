"""Automatically filter all raw ECG/PPG recordings for later visual review."""

from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd
from scipy import signal

from .data_loader import RAW_DIR, load_recordings


OUTPUT_DIR = RAW_DIR.parent / "cleaned" / "automatic"
METHOD_VERSION = "1.0"
EDGE_SECONDS = 2.0
ECG_BAND_HZ = (0.5, 35.0)
PPG_BAND_HZ = (0.5, 8.0)


def _export_grid(time):
    """Estimate the export step and locate breaks without inserting timestamps."""
    dt = np.diff(time)
    if not len(dt) or not np.isfinite(time).all() or (dt <= 0).any():
        raise ValueError("Filtering requires at least two finite, increasing timestamps")
    step = np.median(dt)
    multiples = np.rint(dt / step)
    if (multiples < 1).any() or not np.allclose(dt / step, multiples, rtol=0, atol=1e-6):
        raise ValueError("Uneven export timestamps: a regular time grid could not be established")
    rate = 1.0 / dt[multiples == 1].mean()
    if rate / 2 <= ECG_BAND_HZ[1]:
        raise ValueError("Export grid too slow for the 35 Hz ECG cutoff")
    return rate, np.flatnonzero(multiples > 1) + 1


def _filter_channel(values, sos, rate, time_breaks):
    """Filter independent runs of available samples and flag their boundaries."""
    cleaned = np.full(len(values), np.nan)
    status = np.full(len(values), "missing_input", dtype=object)
    available = np.isfinite(values)
    changes = np.flatnonzero(available[1:] != available[:-1]) + 1
    bounds = np.unique(np.r_[0, changes, time_breaks, len(values)])
    edge = round(EDGE_SECONDS * rate)
    for start, stop in zip(bounds[:-1], bounds[1:]):
        if not available[start]:
            continue
        if stop - start <= 2 * edge:
            status[start:stop] = "too_short"
            continue
        cleaned[start:stop] = signal.sosfiltfilt(sos, values[start:stop], padlen=edge)
        status[start:stop] = "filtered"
        status[start:start + edge] = "filter_edge"
        status[stop - edge:stop] = "filter_edge"
    return cleaned, status


def clean_recording(samples: pd.DataFrame) -> pd.DataFrame:
    """Append automatic waveforms and per-channel processing status on the input grid."""
    rate, time_breaks = _export_grid(samples["time_s"].to_numpy())
    ecg_filter = signal.butter(4, ECG_BAND_HZ, btype="bandpass", fs=rate, output="sos")
    if 50 < rate / 2:
        notch = signal.iirnotch(50, Q=30, fs=rate)
        ecg_filter = np.vstack((signal.tf2sos(*notch), ecg_filter))
    ppg_filter = signal.butter(2, PPG_BAND_HZ, btype="bandpass", fs=rate, output="sos")

    result = samples.copy()
    for channel, unit, sos in (("ecg", "mv", ecg_filter), ("ppg", "v", ppg_filter)):
        values = samples[f"{channel}_raw_{unit}"].to_numpy()
        cleaned, status = _filter_channel(values, sos, rate, time_breaks)
        result[f"{channel}_clean_{unit}"] = cleaned
        result[f"{channel}_status"] = status
    result["export_grid_hz"] = rate
    result["cleaning_version"] = METHOD_VERSION
    result["review_status"] = "unreviewed"
    return result


def _save_csv(samples, destination):
    # A failed export must leave the previous complete recording available for review.
    with NamedTemporaryFile(dir=destination.parent, suffix=".tmp", delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        samples.to_csv(temporary, index=True, index_label="sample_index")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    recordings = load_recordings()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, samples in recordings.items():
        try:
            cleaned = clean_recording(samples)
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
        cleaned.insert(0, "recording_id", name)
        _save_csv(cleaned, OUTPUT_DIR / f"{name}.csv")
        print(f"{name}: {len(cleaned):,} rows, "
              f"{cleaned.ecg_clean_mv.count():,} filtered ECG, "
              f"{cleaned.ppg_clean_v.count():,} filtered PPG")
    print(f"Saved {len(recordings)} automatically cleaned recordings to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
