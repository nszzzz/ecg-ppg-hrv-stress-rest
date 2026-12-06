"""Validate the exported timeline and summarize observed waveform coverage."""

import math

import numpy as np


def export_grid(time):
    dt = np.diff(time)
    if not len(dt) or not np.isfinite(time).all() or (dt <= 0).any():
        raise ValueError("Expected at least two finite, increasing timestamps")
    step = np.median(dt)
    multiples = np.rint(dt / step)
    if (multiples < 1).any() or not np.allclose(dt / step, multiples, rtol=0, atol=1e-6):
        raise ValueError("Uneven export timestamps: a regular time grid could not be established")
    rate = 1.0 / dt[multiples == 1].mean()
    return rate, np.flatnonzero(multiples > 1) + 1


def recording_report(samples, metadata=None):
    time = samples.time_s.to_numpy()
    rate, breaks = export_grid(time)
    metadata = {} if metadata is None else metadata
    if not isinstance(metadata, dict):
        raise ValueError("Acquisition metadata must be a JSON object")
    native = {}
    for channel in ("ecg", "ppg"):
        value = metadata.get(f"{channel}_native_hz")
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value <= 0):
            raise ValueError(f"{channel}_native_hz must be positive and finite")
        native[channel] = value
    report = dict(rows=len(time), first_s=float(time[0]), last_s=float(time[-1]),
                  span_s=float(time[-1] - time[0]), export_grid_hz=rate, native_hz=native,
                  gaps=[dict(previous_s=float(time[i-1]), next_s=float(time[i]),
                             missing_samples=round((time[i]-time[i-1])*rate)-1) for i in breaks],
                  channels={}, phases={})
    for channel, column in (("ecg", "ecg_raw_mv"), ("ppg", "ppg_raw_v")):
        present = samples[column].notna().to_numpy()
        observed = time[present]
        report["channels"][channel] = dict(present_rows=len(observed), blank_rows=int((~present).sum()),
                                            last_present_s=float(observed[-1]) if len(observed) else None)
        if time[0] == 0:
            for start, phase in ((0, "REST"), (60, "STRESS"), (120, "RECOVERY")):
                count = int((present & (time >= start) & (time < start + 60)).sum())
                expected = math.ceil(round((start + 60)*rate, 8)) - math.ceil(round(start*rate, 8))
                report["phases"].setdefault(phase, {})[channel] = dict(present=count, expected=expected)
    report["phase_status"] = "available" if time[0] == 0 else "blocked: recording start is unverified"
    return report
