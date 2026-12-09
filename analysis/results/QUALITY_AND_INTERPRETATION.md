# Analysis quality and interpretation notes

- Dataset: 5 recording IDs. Confirm whether these correspond to distinct participants before inferential analysis.
- Phases: REST [0,60), STRESS [60,120), RECOVERY [120,180) seconds.
- Inputs: only `approved_intervals.csv` matched exactly against usable rows in `interval_audit.csv`, with matching quality JSON. This does **not** mean that manual beat review is conclusively certified.
- Rates use `60000 / mean(interval_ms)`; SDNN uses sample standard deviation; RMSSD uses only adjacent retained intervals sharing a reviewed peak (no bridging excluded intervals).
- Coverage threshold 45/60 s and rate discrepancy threshold 20 beats/min are exploratory quality screens, not validated medical criteria.
- Recording 04 PPG is excluded from provisional ECG–PPG comparison pending beat re-review; its capture ends partway through STRESS and has no RECOVERY. Raw numbers remain visible in `phase_metrics_all.csv`.
- IMPORTANT: 60-second HRV epochs are ultra-short-term, not conventional five-minute short-term records. SDNN and RMSSD estimates may be less reliable and cannot be treated as equivalent to five-minute norms.
- Comparisons are descriptive only. No p-values or claims about stress biomarkers; protocol order, breathing, artifacts, participant IDs, and missing data require confirmation.
- Figures showing ECG–PPG difference are exploratory, **not** evidence of validated method agreement. Bland–Altman limits and bias need enough independently validated paired observations.
- Source CSV files are unchanged. Fix errors in upstream peak review and export a new version, then rerun the analysis.

## QC screens by recording/phase

| recording_id   | phase    |   coverage_s_ecg |   coverage_s_ppg |   mean_rate_difference_bpm | screen_flag                      |
|:---------------|:---------|-----------------:|-----------------:|---------------------------:|:---------------------------------|
| recording_01   | RECOVERY |            58.7  |            58.72 |                      -0.02 | NONE                             |
| recording_01   | REST     |            59.25 |            59.18 |                       0.08 | NONE                             |
| recording_01   | STRESS   |            59.52 |            59.21 |                       0.41 | NONE                             |
| recording_02   | RECOVERY |            55.99 |            55.69 |                       0.44 | NONE                             |
| recording_02   | REST     |            47.9  |            58.97 |                       0.69 | ECG_PPG_COVERAGE_MISMATCH_REVIEW |
| recording_02   | STRESS   |            58.1  |            59.38 |                       0.1  | PPG_RMSSD_DIVERGENCE_REVIEW      |
| recording_03   | RECOVERY |            59.68 |            58.64 |                       0.27 | NONE                             |
| recording_03   | REST     |            59.1  |            59.05 |                       0.07 | NONE                             |
| recording_03   | STRESS   |            59.36 |            54.18 |                       0.04 | NONE                             |
| recording_04   | RECOVERY |            59.26 |           nan    |                     nan    | REVIEW_RECORDING_04_PPG          |
| recording_04   | REST     |            58.84 |            57.26 |                      57.29 | REVIEW_RECORDING_04_PPG          |
| recording_04   | STRESS   |            58.36 |            38.78 |                      32.2  | REVIEW_RECORDING_04_PPG          |
| recording_05   | RECOVERY |            58.89 |            56.19 |                       6.53 | PPG_RMSSD_DIVERGENCE_REVIEW      |
| recording_05   | REST     |            57.41 |            59.04 |                       0.08 | PPG_RMSSD_DIVERGENCE_REVIEW      |
| recording_05   | STRESS   |            57.6  |            56.37 |                       0.79 | PPG_RMSSD_DIVERGENCE_REVIEW      |
