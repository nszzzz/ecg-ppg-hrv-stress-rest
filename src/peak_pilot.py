"""Generate review-only NeuroKit2 peak candidates for one cleaned recording."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import neurokit2 as nk
import numpy as np
import pandas as pd

from .preprocessing import OUTPUT_DIR as CLEAN_DIR

QC_DIR = CLEAN_DIR.parents[2] / "reports" / "quality_control"
CHANNELS = (("ecg", "mv"), ("ppg", "v"))


def detect_channel(frame, channel, unit, rate):
    time = frame.time_s.to_numpy()
    values = frame[f"{channel}_clean_{unit}"].to_numpy()
    eligible = frame[f"{channel}_status"].eq("filtered").to_numpy() & np.isfinite(values)
    breaks = (np.diff(time) > 1.5 / rate) | (eligible[1:] != eligible[:-1])
    bounds = np.r_[0, np.flatnonzero(breaks) + 1, len(time)]
    beats, scores, issues = [], [], []
    for start, stop in zip(bounds[:-1], bounds[1:]):
        if not eligible[start]:
            continue
        x = values[start:stop]
        if len(x) < 10 * rate or np.ptp(x) == 0:
            issues.append([int(start), int(stop), "short or constant detection span"])
            continue
        if channel == "ecg":
            _, info = nk.ecg_peaks(x, sampling_rate=rate, method="neurokit", correct_artifacts=False)
            peaks = np.asarray(info["ECG_R_Peaks"], dtype=int)
        else:
            _, info = nk.ppg_peaks(x, sampling_rate=rate, method="elgendi", correct_artifacts=False)
            peaks = np.asarray(info["PPG_Peaks"], dtype=int)
        if len(peaks) < 4:
            issues.append([int(start), int(stop), "fewer than four peak candidates"])
            scores.extend([None] * len(peaks))
        else:
            if channel == "ecg":
                quality = nk.ecg_quality(x, rpeaks=peaks, sampling_rate=rate, method="templatematch")
            else:
                quality = nk.ppg_quality(x, peaks=peaks, sampling_rate=rate, method="templatematch")
            for i, peak in enumerate(peaks):
                # The package extends quality beyond the beats used in its template.
                value = quality[peak] if 0 < i < len(peaks) - 1 else np.nan
                scores.append(float(value) if np.isfinite(value) else None)
                if np.isfinite(value) and value < .5:
                    issues.append([int(start + peak), int(start + peak + 1), "low template similarity"])
        intervals = pd.Series(np.diff(time[start + peaks]))
        median = intervals.rolling(9, center=True, min_periods=3).median()
        unusual = (intervals < .5 * median) | (intervals > 1.5 * median)
        for i in np.flatnonzero(unusual):
            issues.append([int(start + peaks[i]), int(start + peaks[i + 1]) + 1, "unusual interval"])
        beats.extend((start + peaks).tolist())
    return {"peaks": beats, "template_similarity": scores, "issues": issues}


def run(path, destination):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        stream.seek(0)
        frame = pd.read_csv(stream)
    if frame.empty or not np.array_equal(frame.sample_index, np.arange(len(frame))):
        raise ValueError("Expected the complete cleaned export with its original row index")
    rate = float(frame.export_grid_hz.iloc[0])
    if not np.isfinite(rate) or rate <= 0 or not frame.export_grid_hz.eq(rate).all():
        raise ValueError("Expected a single positive export grid frequency")
    result = {"sha256": digest, "recording": path.stem, "neurokit_version": nk.__version__,
              "status": "automatic_unreviewed", "ecg_method": "neurokit", "ppg_method": "elgendi"}
    for channel, unit in CHANNELS:
        result[channel] = detect_channel(frame, channel, unit, rate)
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / (path.stem + ".json")
    with NamedTemporaryFile(dir=destination, delete=False) as handle:
        tmp = Path(handle.name)
    try:
        tmp.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
        tmp.replace(output)
    finally:
        tmp.unlink(missing_ok=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", nargs="?", default="recording_04",
                        choices=sorted(p.stem for p in CLEAN_DIR.glob("*.csv")))
    name = parser.parse_args().recording
    result = run(CLEAN_DIR / f"{name}.csv", QC_DIR / "peak_candidates")
    for ch, _ in CHANNELS:
        print(f"{name} {ch.upper()}: {len(result[ch]['peaks'])} unreviewed candidates, "
              f"{len(result[ch]['issues'])} flagged intervals/spans")
