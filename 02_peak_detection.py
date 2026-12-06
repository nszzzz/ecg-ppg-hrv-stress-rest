"""Generate review-only candidates and full-timeline biopeaks inputs."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import neurokit2 as nk
import numpy as np
import pandas as pd

from workflow_io import CHANNELS, GOOD, approvals, load_clean, read_json, sha, version_folder, write_json

METHOD = {"ecg":"neurokit", "ppg":"elgendi"}


def candidates(frame, grid, ch, rate):
    values = frame[ch].to_numpy()
    valid = np.isfinite(values) & frame[ch+"_status"].isin(GOOD).to_numpy()
    cuts = np.flatnonzero((valid[1:] != valid[:-1]) | (np.diff(grid)!=1))+1
    peaks, warnings = [], []
    for rows in np.split(np.arange(len(frame)), cuts):
        if not valid[rows[0]]:
            continue
        x = values[rows]
        if len(x)<10*rate or np.ptp(x)==0:
            reason = "short or constant detection span"
        else:
            func, key = (nk.ecg_peaks,"ECG_R_Peaks") if ch=="ecg" else (nk.ppg_peaks,"PPG_Peaks")
            try:
                _, info = func(x,sampling_rate=rate,method=METHOD[ch],correct_artifacts=False)
                indices = np.asarray(info[key],dtype=int)
                peaks.extend(rows[indices].tolist())
                if len(indices):
                    continue
                reason = "no automatic peaks"
            except (ValueError, IndexError, ZeroDivisionError) as exc:
                reason = f"detector could not process span: {exc}"
        warnings.append(dict(channel=ch,start_s=grid[rows[0]]/rate,end_s=(grid[rows[-1]]+1)/rate,reason=reason))
    return np.asarray(peaks,dtype=int), warnings


def prepare(path):
    meta, frame, grid = load_clean(path)
    rate = meta["export_grid_hz"]
    auto = version_folder("peaks_auto",meta)
    auto.parent.mkdir(parents=True,exist_ok=True)
    if not auto.exists():
        with TemporaryDirectory(dir=auto.parent) as tmp:
            stage = Path(tmp)/"bundle"
            stage.mkdir()
            warnings = []
            for ch in CHANNELS:
                peaks, issues = candidates(frame,grid,ch,rate)
                warnings.extend(issues)
                times = frame.time_s.to_numpy()[peaks]
                table = pd.DataFrame(dict(sample_index=peaks,time_s=times))
                table = table.assign(recording_id=meta["recording_id"],channel=ch,method=METHOD[ch],
                                     export_grid_hz=rate,correct_artifacts=False)
                table.to_csv(stage/f"{ch}_detections.csv",index=False)
                pd.DataFrame({"peaks":times}).to_csv(stage/f"{ch}_peaks.csv",index=False)
                # Biopeaks Custom uses a constant grid. Two columns keep empty signal rows in the reader.
                wave = pd.Series(frame[ch].to_numpy(),index=grid).reindex(range(grid[-1]+1))
                wave.rename("signal").to_csv(stage/f"{ch}_signal.csv",index_label="grid_index")
            write_json(stage/"detection.json",dict(cleaning_sha256=sha(path),neurokit2=nk.__version__,
                       warnings=warnings,files={p.name:sha(p) for p in stage.glob("*.csv")}))
            stage.rename(auto)
    detection = read_json(auto/"detection.json")
    if detection["cleaning_sha256"]!=sha(path) or any(sha(auto/f)!=h for f,h in detection["files"].items()):
        raise ValueError("Automatic bundle changed. Restore it before review.")
    review = version_folder("peaks_reviewed",meta)
    review.mkdir(parents=True,exist_ok=True)
    log = dict(recording_id=meta["recording_id"],version=meta["version"],detection_sha256=sha(auto/"detection.json"),
               channels={ch:dict(status="unreviewed",consecutive_beats_verified=False,reviewed_sha256="",
                                 exclusions=[],notes="") for ch in CHANNELS})
    import json
    try:
        with (review/"review.json").open("x",encoding="utf-8") as handle:
            json.dump(log,handle,indent=2)
    except FileExistsError:
        pass
    print(f"Biopeaks inputs: {auto} | reviewed files: {review} | export grid: {rate:g} Hz")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording",nargs="?",help="Recording ID; omit to process all approved recordings")
    paths=approvals(parser.parse_args().recording)
    if not paths:
        print("No paired cleaning approvals yet. Review notebook 01 first.")
    for path in paths:
        prepare(path)
