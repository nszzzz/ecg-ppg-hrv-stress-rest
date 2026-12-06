"""Shared input checks for detection and interval export. Run from the project root."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path("data")
CHANNELS = ("ecg", "ppg")
GOOD = ("available", "filtered")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")


def approvals(recording=None):
    """Select the most recent paired cleaning approval for each recording."""
    groups = {}
    for path in sorted((DATA/"cleaned").glob("*/*/approval.json")):
        name = path.parent.parent.name
        if recording is None or name == recording:
            groups[name] = path
    if recording and recording not in groups:
        raise ValueError(f"No paired cleaning approval for {recording}.")
    return list(groups.values())


def load_clean(path):
    meta = read_json(path)
    name, ver = path.parent.parent.name, path.parent.name
    if (meta["status"], meta["recording_id"], meta["version"]) != ("cleaning_approved", name, ver):
        raise ValueError(f"Invalid approval identity: {path}")
    csv = path.with_name("signal.csv")
    if sha(csv) != meta["signal_sha256"]:
        raise ValueError(f"Cleaned file changed: {csv}")
    raw = [p for p in (DATA/"raw").iterdir() if p.suffix.lower()==".csv" and p.stem==name]
    if len(raw)!=1 or sha(raw[0])!=meta["raw_sha256"]:
        raise ValueError(f"Raw source changed or missing: {name}")
    frame = pd.read_csv(csv)
    rate = float(meta["export_grid_hz"])
    if not np.isfinite(rate) or rate <= 0 or frame.empty:
        raise ValueError("Invalid export frequency or empty recording.")
    scaled = frame.time_s.to_numpy()*rate
    grid = np.rint(scaled).astype(np.int64)
    if (not np.array_equal(frame.sample_index, np.arange(len(frame))) or grid[0]!=0
            or (np.diff(grid)<=0).any() or not np.allclose(scaled,grid,rtol=0,atol=1e-5)):
        raise ValueError("Cannot map original rows to a regular elapsed-time grid.")
    return meta, frame, grid


def version_folder(kind, meta):
    return DATA/kind/meta["recording_id"]/meta["version"]
