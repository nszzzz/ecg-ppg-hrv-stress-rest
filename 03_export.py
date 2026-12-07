"""Calculate RR / PP intervals directly from saved biopeaks-reviewed CSV files.

No manual JSON approval, SHA copying, or status editing is required. Automatic
plausibility checks are *not* proof that every retained interval is correct.
"""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from workflow_io import CHANNELS, GOOD, approvals, load_clean, read_json, sha, version_folder, write_json

SCRIPT = Path(__file__).resolve()
COLUMNS = ["recording_id", "cleaning_version", "channel", "interval_type",
           "start_index", "end_index", "start_s", "end_s", "duration_ms",
           "phase", "review_status", "usable", "exclusion_reason"]


def phase(t):
    if 0 <= t < 180:
        return ("REST", "STRESS", "RECOVERY")[int(t // 60)]
    return "OUTSIDE"


def reviewed_indices(path, grid, values, rate):
    table = pd.read_csv(path)
    if list(table.columns) != ["peaks"]:
        raise ValueError(f"{path}: expected a single 'peaks' column with times in seconds")
    times = table.peaks.to_numpy(dtype=float)
    if not np.isfinite(times).all() or (np.diff(times) <= 0).any():
        raise ValueError(f"{path}: nonfinite, unordered or duplicate peaks")
    scaled = times * rate
    ticks = np.rint(scaled).astype(np.int64)
    rows = np.searchsorted(grid, ticks)
    if (not np.allclose(ticks, scaled, atol=1e-5, rtol=0)
            or (rows >= len(grid)).any()
            or not np.array_equal(grid[rows], ticks)
            or (np.diff(rows) <= 0).any()
            or not np.isfinite(values[rows]).all()):
        raise ValueError(f"{path}: peaks do not align with valid original signal samples")
    return rows


def read_exclusions(review_path, channel):
    """Use exclusions if already documented; never require editing review.json."""
    if not review_path.exists():
        return []
    decision = read_json(review_path).get("channels", {}).get(channel, {})
    ranges = decision.get("exclusions", [])
    if not isinstance(ranges, list):
        raise ValueError(f"{review_path}: {channel} exclusions must be a list")
    for item in ranges:
        a, b = item.get("start_s"), item.get("end_s")
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float))
                and np.isfinite(a) and np.isfinite(b) and 0 <= a < b):
            raise ValueError(f"Invalid {channel} exclusion: {item}")
    return ranges


def intervals(frame, grid, peaks, ch, meta, exclusions):
    # The local median is ONLY a conservative warning/screen for obvious skipped
    # beats or false detections. It cannot establish physiological consecutiveness.
    times = frame.time_s.to_numpy()
    durations = np.diff(times[peaks])  # seconds
    labels = [phase(t) if phase(t) == phase(u) else "CROSSING"
              for t, u in zip(times[peaks[:-1]], times[peaks[1:]])]
    rows = []
    for j, (a, b) in enumerate(zip(peaks[:-1], peaks[1:])):
        start, end = times[a], times[b]
        label = labels[j]
        reasons = []
        if label == "CROSSING":
            reasons.append("phase boundary")
        elif label == "OUTSIDE":
            reasons.append("outside protocol")
        if grid[b] - grid[a] != b - a:
            reasons.append("timestamp gap")
        flags = frame[ch + "_status"].iloc[a:b + 1]
        reasons.extend(str(x) for x in flags[~flags.isin(GOOD)].unique())
        if not np.isfinite(frame[ch].iloc[a:b + 1]).all():
            reasons.append("missing waveform")
        for item in exclusions:
            if start < item["end_s"] and end > item["start_s"]:
                reasons.append("reviewed exclusion: " + str(item.get("reason", "bad signal")))
        # Look only at nearby intervals within the SAME experimental phase.
        neighbors = [durations[k] for k in range(max(0, j - 5), min(len(durations), j + 6))
                     if k != j and labels[k] == label and 0.3 <= durations[k] <= 2.0]
        if len(neighbors) >= 3:
            local_med = float(np.median(neighbors))
            if durations[j] > 1.6 * local_med:
                reasons.append("suspicious long interval / possible missed beat")
            if durations[j] < 0.55 * local_med:
                reasons.append("suspicious short interval / possible false peak")
        if durations[j] < 0.3 or durations[j] > 2.0:
            reasons.append("interval outside conservative 300–2000 ms QC range")
        rows.append((meta["recording_id"], meta["version"], ch,
                     "RR" if ch == "ecg" else "PP", int(a), int(b), float(start),
                     float(end), float(durations[j] * 1000), label, "saved_reviewed_peaks",
                     not bool(reasons), " | ".join(dict.fromkeys(reasons))))
    return pd.DataFrame(rows, columns=COLUMNS)


def export(path, hashes=False):
    meta, frame, grid = load_clean(path)
    review = version_folder("peaks_reviewed", meta)
    log = review / "review.json"
    files = {ch: review / f"{ch}_reviewed.csv" for ch in CHANNELS}
    if hashes:
        for ch, p in files.items():
            if p.exists():
                print(p, sha(p))
        return
    tables = []
    counts = {}
    for ch, p in files.items():
        if not p.exists():
            counts[ch] = {"status": "no_saved_peaks"}
            continue
        indices = reviewed_indices(p, grid, frame[ch].to_numpy(), meta["export_grid_hz"])
        if len(indices) < 2:
            counts[ch] = {"status": "fewer_than_two_peaks", "peaks": int(len(indices))}
            continue
        exclusions = read_exclusions(log, ch)
        table = intervals(frame, grid, indices, ch, meta, exclusions)
        tables.append(table)
        counts[ch] = {"status": "calculated_from_saved_peaks", "peaks": len(indices),
                      "usable_intervals": int(table.usable.sum()),
                      "flagged_intervals": int((~table.usable).sum()),
                      "exclusions_provided": len(exclusions)}
    if not tables:
        print(f"{meta['recording_id']}: no saved reviewed peak files with enough peaks")
        return
    result = pd.concat(tables, ignore_index=True)
    # Revision changes whenever saved peak CSVs, optional exclusions, or exporter change.
    fingerprint = {"exporter": sha(SCRIPT), "approval": sha(path),
                   "peaks": {ch: sha(p) if p.exists() else None for ch, p in files.items()},
                   "review_log": sha(log) if log.exists() else None}
    revision = hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode()).hexdigest()[:20]
    parent = version_folder("analysis_ready", meta)
    target = parent / revision
    if target.exists():
        print(f"Existing export: {target}")
        return
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=parent) as tmp:
        stage = Path(tmp) / "bundle"
        stage.mkdir()
        result.to_csv(stage / "interval_audit.csv", index=False)
        # Keep the existing downstream filename for compatibility. "Approved" means
        # screened by the explicit QC rules here, NOT scientifically validated.
        result.loc[result.usable].to_csv(stage / "approved_intervals.csv", index=False)
        write_json(stage / "quality.json", {
            "recording_id": meta["recording_id"], "version": meta["version"],
            "interval_validation": "automated_QC_only_not_manual_certification",
            "important": "Only saved peaks are inputs. Plausible-length intervals can still span missed beats. Review the audit and missing-beat gaps before HRV/PRV statistics.",
            "channels": counts, "input_fingerprints": fingerprint,
        })
        stage.rename(target)
    print(f"{meta['recording_id']}: calculated {len(result)} candidate intervals; "
          f"{int(result.usable.sum())} passed basic QC, {int((~result.usable).sum())} flagged -> {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", nargs="?", help="Recording ID; omit for all recordings")
    parser.add_argument("--hashes", action="store_true", help="Optional: print peak-file checksums")
    args = parser.parse_args()
    paths = approvals(args.recording)
    if not paths:
        print("No cleaning selections found; nothing to export.")
    for path in paths:
        export(path, hashes=args.hashes)
