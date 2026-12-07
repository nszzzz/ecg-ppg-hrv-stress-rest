# BSP Topic 2 — Analysis handoff (preliminary)

**Contents:** `analysis.ipynb`, `run_analysis.py`, source interval exports in `input/analysis_ready/`, and generated tables/figures in `results/`.

## Quick start
1. Extract the ZIP. Open a terminal in the `analysis` directory.
2. Install Python 3.11+ and run `python -m pip install -r requirements.txt`.
3. Run `python run_analysis.py` to regenerate the results.
4. Run `jupyter lab` and open `analysis.ipynb` to step through the calculations and display figures.

To add this to the existing repository, copy the entire `analysis` folder into your repository root. The `input/analysis_ready` files are copies from the supplied data archive, not modified measurements. If your teammate delivers corrected revisions, remove the outdated recording folder under `input/analysis_ready` and copy in the new one. The script refuses multiple revisions for one recording to prevent accidental mixing.

## Results overview
- `phase_metrics_all.csv`: every available recording, channel, and phase (unfiltered for serious flags; exploratory only).
- `method_comparison_qc.csv`: ECG/PPG comparison with quality screens.
- `method_comparison_provisional.csv`: only rows passing *initial* QC screens; **not manually validated**.
- `phase_changes_descriptive.csv`: per-recording phase changes summarized without inappropriate beat-level hypothesis tests.
- `audit_reason_counts.csv`: documented rejected intervals from exporter.
- `quality_sources.csv`: provenance and quality statuses returned by exporter.
- `QUALITY_AND_INTERPRETATION.md`: concerns requiring teammate/lecturer review.
- `*.png`: preliminary figures.

## Key limitations and pending actions
1. Original export says `automated_QC_only_not_manual_certification`: the manual editor work described by the teammate is **not the same as a fully attested, completed review** in the supplied quality files.
2. **Recording 04 PPG**: resting rate ~121/min versus ECG ~63/min, missing recovery, partial stress. Recheck waveform and PPG peaks; do not silently halve peaks or reinterpret the PPG signal.
3. Other PPG RMSSD divergences and an ECG/PPG coverage mismatch are flagged for manual review. The exploratory screens (20 bpm, 50 ms RMSSD difference, 8 s coverage difference, and minimum 45 s coverage) are operational thresholds, NOT medically validated exclusion criteria.
4. The 60-second phases are ultra-short recordings. Report limitations for SDNN and RMSSD; do not use five-minute reference norms as though they apply.
5. Confirm whether the five recording IDs correspond to separate participants, and check the lecturer's participant/measurement requirements.
6. All retained interval rows are checked against exporter audit rows and time lengths; discrepancies raise errors rather than being silently repaired.
7. Code **does not** claim that cleaned waveforms and manually edited peak coordinates have been independently inspected visually. That work remains for the measurement/processing team.
8. Pseudonymous recordings remain physiological research data. Keep the ZIP private as required by the study's data management rules. Do not commit raw or participant-linked recordings to a public repository.

## Equations
- Mean rate (beats/min): `60000 / mean(interval length in ms)`.
- SDNN (ms): sample standard deviation of consecutive retained normal RR intervals; PPG analog is a PRV metric.
- RMSSD (ms): square root of the mean of squared differences **only across retained adjacent intervals sharing the same peak**.

For report text, call ECG metrics HRV and PPG metrics PRV. Mean heart rate can differ from mean instantaneous heart rate; this program uses rate derived from mean interval length.
