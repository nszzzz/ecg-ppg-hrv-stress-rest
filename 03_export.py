"""Export reviewed intervals only after checking the current cleaning and review versions."""
import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from workflow_io import CHANNELS, GOOD, approvals, load_clean, read_json, sha, version_folder, write_json

SCRIPT = Path(__file__).resolve()


def phase(t):
    if 0 <= t < 180:
        return ("REST","STRESS","RECOVERY")[int(t//60)]
    return "OUTSIDE"


def reviewed_indices(path, grid, values, rate):
    table = pd.read_csv(path)
    if list(table.columns)!=["peaks"]:
        raise ValueError(f"{path}: expected one peaks column in seconds")
    times = table.peaks.to_numpy(dtype=float)
    if not np.isfinite(times).all() or (np.diff(times)<=0).any():
        raise ValueError(f"{path}: nonfinite, unordered or duplicate peaks")
    scaled = times*rate
    ticks = np.rint(scaled).astype(np.int64)
    rows = np.searchsorted(grid,ticks)
    if (not np.allclose(ticks,scaled,atol=1e-5,rtol=0) or (rows>=len(grid)).any()
            or not np.array_equal(grid[rows],ticks) or (np.diff(rows)<=0).any()
            or not np.isfinite(values[rows]).all()):
        raise ValueError(f"{path}: peak outside available signal or off the original grid")
    return rows


def intervals(frame, grid, peaks, ch, meta, decision):
    status = decision["status"]
    excluded = decision["exclusions"]
    if not isinstance(excluded,list) or (status=="partial" and not excluded):
        raise ValueError("Partial approval requires explicit exclusion ranges.")
    for item in excluded:
        if not (0 <= item["start_s"] < item["end_s"] and np.isfinite(item["end_s"])
                and str(item["reason"]).strip()):
            raise ValueError(f"Invalid exclusion: {item}")
    rows=[]
    for a,b in zip(peaks[:-1],peaks[1:]):
        start,end = frame.time_s.iat[a],frame.time_s.iat[b]
        reasons=[]
        label=phase(start)
        if label!=phase(end):
            label="CROSSING"
            reasons.append("phase boundary")
        elif label=="OUTSIDE":
            reasons.append("outside protocol")
        if grid[b]-grid[a]!=b-a:
            reasons.append("timestamp gap")
        flags=frame[ch+"_status"].iloc[a:b+1]
        reasons.extend(str(x) for x in flags[~flags.isin(GOOD)].unique())
        if not np.isfinite(frame[ch].iloc[a:b+1]).all():
            reasons.append("missing waveform")
        reasons.extend(item["reason"] for item in excluded if start<item["end_s"] and end>=item["start_s"])
        rows.append((meta["recording_id"],meta["version"],ch,"RR" if ch=="ecg" else "PP",a,b,
                     start,end,(end-start)*1000,label,status,not reasons," | ".join(reasons)))
    return pd.DataFrame(rows,columns=["recording_id","cleaning_version","channel","interval_type",
                          "start_index","end_index","start_s","end_s","duration_ms","phase",
                          "review_status","usable","exclusion_reason"])


def export(path, hashes=False):
    meta,frame,grid=load_clean(path)
    auto=version_folder("peaks_auto",meta)
    review=version_folder("peaks_reviewed",meta)
    log=review/"review.json"
    if not log.exists():
        print(f"{meta['recording_id']}: waiting for detection and manual review")
        return
    if hashes:
        for ch in CHANNELS:
            p=review/f"{ch}_reviewed.csv"
            if p.exists():
                print(p,sha(p))
        return
    log_hash=sha(log)
    decisions=read_json(log)
    detection=auto/"detection.json"
    if (decisions["recording_id"]!=meta["recording_id"] or decisions["version"]!=meta["version"]
            or decisions["detection_sha256"]!=sha(detection) or read_json(detection)["cleaning_sha256"]!=sha(path)):
        raise ValueError("Review does not match the current detection and cleaning approval.")
    for f,h in read_json(detection)["files"].items():
        if sha(auto/f)!=h:
            raise ValueError(f"Changed biopeaks input: {f}")
    tables=[]
    counts={}
    for ch in CHANNELS:
        decision=decisions["channels"][ch]
        status=decision["status"]
        if status in ("unreviewed","rejected"):
            if status=="rejected" and not decision["notes"].strip():
                raise ValueError("Record a reason in notes for a rejected channel.")
            counts[ch]=dict(status=status,notes=decision["notes"])
            continue
        if status not in ("approved","partial") or decision["consecutive_beats_verified"] is not True:
            raise ValueError(f"{ch}: confirm consecutive beats outside documented exclusions.")
        p=review/f"{ch}_reviewed.csv"
        if sha(p)!=decision["reviewed_sha256"]:
            raise ValueError(f"{ch}: reviewed CSV fingerprint mismatch; verify the file and review decision.")
        indices=reviewed_indices(p,grid,frame[ch].to_numpy(),meta["export_grid_hz"])
        if len(indices)<2:
            raise ValueError(f"{ch}: fewer than two reviewed peaks. Use rejected if unusable.")
        table=intervals(frame,grid,indices,ch,meta,decision)
        tables.append(table)
        counts[ch]=dict(status=status,peaks=len(indices),accepted=int(table.usable.sum()),
                        excluded=int((~table.usable).sum()),notes=decision["notes"])
        if sha(p)!=decision["reviewed_sha256"]:
            raise ValueError("Reviewed file changed during export.")
    if not tables:
        print(f"{meta['recording_id']}: no approved channel intervals to export")
        return
    if sha(log)!=log_hash:
        raise ValueError("Review decisions changed during export.")
    result=pd.concat(tables,ignore_index=True)
    # Bind snapshots to both the decisions and the implementation that interpreted them.
    revision=hashlib.sha256((log_hash+sha(SCRIPT)).encode()).hexdigest()[:20]
    parent=version_folder("analysis_ready",meta)
    target=parent/revision
    if target.exists():
        print(f"Existing export: {target}")
        return
    parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=parent) as tmp:
        stage=Path(tmp)/"bundle"
        stage.mkdir()
        result.to_csv(stage/"interval_audit.csv",index=False)
        result.loc[result.usable].to_csv(stage/"approved_intervals.csv",index=False)
        write_json(stage/"quality.json",dict(recording_id=meta["recording_id"],version=meta["version"],
                   review_sha256=log_hash,decisions=decisions,channels=counts))
        stage.rename(target)
    print(f"Exported {int(result.usable.sum())} usable of {len(result)} candidate intervals to {target}")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording",nargs="?",help="Recording ID; omit to export all current approvals")
    parser.add_argument("--hashes",action="store_true",help="Print reviewed file hashes for the manual review log")
    args=parser.parse_args()
    paths=approvals(args.recording)
    if not paths:
        print("No paired cleaning approvals yet. Nothing to export.")
    for path in paths:
        export(path,args.hashes)
