# BSP 2026 · ECG and PPG under rest and stress

## Project overview

We study how beat-to-beat variability changes under Stroop stress and how closely two measurements agree within the same recording. ECG records electrical activity. Its R peaks define the RR intervals used for heart rate variability (HRV). PPG records peripheral pulse waves. Its systolic peaks define the pulse-to-pulse (PP) intervals used for pulse rate variability (PRV). Changes in pulse arrival delay and signal artifacts can affect agreement.

**Phase 2 provides recording intake and validation.** Run `python bsp.py` to inspect the exported timeline and channel coverage. The interactive filter comparison, approval workflow and final interval export are planned. Earlier waveforms and candidate peaks are provisional research artifacts.

## Experimental protocol

| Phase | Seconds from verified start | Task |
|---|---|---|
| REST | [0, 60) | Rest |
| STRESS | [60, 120) | Computerized Stroop, stimuli approximately every 0.9 s |
| RECOVERY | [120, 180) | Recovery |

Keep samples after 180 s on the original timeline, outside the three phases. The five current files start at zero on a shared 1,000-row/s export grid. Native sensor rates, calibration and hardware delays remain undocumented. Recording 04 has PPG through 99.589 s. Its recovery has no paired pulse data, and its stress coverage is partial. Availability alone cannot establish beat quality. [Measurement inventory](docs/data_description.md)

## Repository structure

```text
bsp.py                       student entry point
requirements.txt             hash-pinned Windows wheels
src/data_loader.py           raw CSV discovery, parsing and schema checks
src/preprocessing.py         existing SciPy reference filters
src/peak_pilot.py            existing NeuroKit2 candidate detector
tests/                       loader, filter and detector tests
docs/data_description.md     inventory, timing evidence and acquisition questions
docs/automatic_cleaning.md   baseline filter design and checks
data/raw/                    private originals and provenance.json
data/cleaned/automatic/      previous provisional cleaned CSVs
reports/quality_control/     private detection, review and recovery artifacts
```

The future interface and notebook will import these shared processing functions. Add modules when there is a tested feature to put in them. The old desktop editor was retired. Its uncommitted source, tests, launcher, setup pins and operating guide were archived locally in `reports/quality_control/pre-redesign-source.zip`. Use a separate working directory if inspecting the archived version. Keep existing review files and the original cleaned inputs together.

## Installation and first run

On the project computer, open PowerShell:

```powershell
cd C:\PPKE\BSP
python bsp.py
```

On a new Windows x64 computer with 64-bit CPython 3.12, first run these commands from the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
python bsp.py
```

The launcher selects the local environment. Expect each recording ID, elapsed time range, first-to-last span, inferred export grid, gap count, last observed sample per channel and phase coverage. The complete report replaces `reports/quality_control/intake.json` atomically after scanning the batch. A missing environment, empty directory, unknown header, malformed row or invalid timestamp produces an error. Resolve the cause against the original export. Keep the original file intact.

## Processing workflow

**Raw → filter review → approved cleaned signal → automatic peaks → manual peak review → interval validation → analysis-ready handoff.**

### How to process a recording

1. **Add a raw recording.** Copy the export to `data/raw/` under a fresh ID such as `recording_06.csv`. Compare SHA-256 values using `Get-FileHash -Algorithm SHA256 <path>` on both copies. Append its original path, current path, byte count and checksum to the private provenance manifest. Preserve acquisition settings and participant/group metadata privately.
2. **Check intake.** Run `python bsp.py load`. The loader accepts semicolon-delimited CSV, decimal commas and empty channel fields. It validates timestamps and required columns. Read present/expected samples per channel in each 60-second phase. The denominator includes absent timestamps and uncovered portions of a short recording. Rows at 180 s and later count only toward whole-recording totals. A nonzero start blocks phase reporting until its origin is confirmed. An irregular grid or malformed file appears as an error while other files are still checked. Any blocked file returns a nonzero exit code. Counts quantify available waveform samples; physiological quality requires review.
3. **Launch the Streamlit/Plotly cleaner and select ECG or PPG. Planned – not yet implemented.** Select the recording and inspect its duration, sampling evidence and channel status.
4. **Inspect ten-second windows and compare filters. Planned – not yet implemented.** Navigate, select times and zoom on aligned raw and filtered traces. Apply each candidate method once per continuous valid run before displaying its windows. Check timing, noise, morphology and filter edges across the recording.
5. **Approve a channel's filter. Planned – not yet implemented.** Save a new version containing exact parameters, grid, input identity, software versions, decision and optional reviewer notes. Previews remain provisional. A changed filter requires a new peak review.
6. **Detect peaks on the approved signal. Planned – not yet implemented.** Reuse the detector prototype. Keep original indices, times, filter/detector provenance and diagnostics. Review ECG and PPG independently.
7. **Open the Systole editor, correct peaks and mark unusable spans. Planned – not yet implemented.** Evaluate the official distribution and editor on real signals before adopting it. Verify load, edit, save and reimport against original sample indices, seconds and bad-segment endpoints, including the missing PPG tail. Retain the original candidates and save reviewer edits separately. A pulse without a discernible fiducial requires an exclusion.
8. **Validate and export RR/PP intervals. Planned – not yet implemented.** Require trustworthy consecutive endpoints and verified timing. Flag boundary crossings, gaps, uncertain beats and excluded spans. Retain excluded intervals and reasons in the audit output. Produce an approved subset and channel/phase QC summaries.

### Acquisition metadata

When documented by the acquisition system, store native channel rates in an optional sibling file such as `data/raw/recording_06.metadata.json` with fields such as `{"ecg_native_hz": 250}`. Omit unknown fields. Rates must be positive finite numbers. These are operator-supplied values. The exported time grid is estimated independently from timestamp steps. It cannot establish hardware synchronization, calibration or device delay. Each gap in the JSON report lists the observed timestamps on either side and the inferred number of missing grid positions. No values are filled in.

### Adding new recordings

Repeat steps 1 and 2 for each of the approximately six expected measurements. Discovery uses the CSV filename stem. Keep IDs stable and unique. Do not infer participant identity or study group from the filename. Later stages become available according to the status table below.

## Filtering methodology and manual review

The retained baseline uses a fourth-order 0.5–35 Hz ECG Butterworth bandpass and a 50 Hz notch (Q = 30) when supported by the grid. PPG uses a second-order 0.5–8 Hz Butterworth bandpass. Filtering each continuous run forward and backward reduces systematic interior delay. It can still shift individual waveform maxima. Gaps divide runs, and the two-second edge regions carry flags. A ten-second display boundary must never introduce a new filtering boundary. [Settings, limitations and verification](docs/automatic_cleaning.md)

The detector prototype uses NeuroKit2's neurokit ECG method and Elgendi PPG method in eligible filtered interiors. Low template similarity and unusual intervals flag candidates for review. These thresholds need comparison with human annotations. Historical manual CSVs use seconds from the original recording start. No migration to Systole or new approval has taken place. [ECG detector](https://neuropsychology.github.io/NeuroKit/_modules/neurokit2/ecg/ecg_peaks.html) · [PPG detector](https://neuropsychology.github.io/NeuroKit/_modules/neurokit2/ppg/ppg_peaks.html)

## Data dictionary

| Files | Important fields and units | Meaning |
|---|---|---|
| Raw CSV and provenance | Elapsed seconds, voltage columns labeled mV/V, original/current paths, bytes, SHA-256 | Original measurement and private custody record |
| Historical cleaned CSV | Recording ID, zero-based sample index, time in s, raw and cleaned channels, export grid in Hz, channel status | Automatic baseline. Status distinguishes filtered interior, filter edge, missing input and too-short run. |
| Peak candidate JSON | Cleaned-input checksum, detector version/method, peak indices, similarity and warning spans | Provisional detections |
| Historical biopeaks version folder | Automatic and saved manual ECG/PPG CSVs contain a peaks column in seconds. Flags and exclusions contain channel, inclusive start, exclusive end and reason. | Preserve source version and both peak lists. Completion markers record editor progress. Earlier notes may also be in review.sqlite3. |
| Approved interval tables and QC summary | Planned fields include recording, phase, channel, start/end in s, duration in ms, usability, exclusion reason, processing and review versions | Future validated export |

## For the analysis team

There is currently no approved interval dataset to load. After Phase 6, use the approved RR or PP subset with its QC summary. Calculate mean HR, SDNN, RMSSD and other justified measures, compare phases and assess ECG–PPG agreement on overlapping usable data. Report duration and accepted beat count. The 60-second phases limit estimates of slower variability. Avoid bridging excluded regions by differencing a list after deleting rejected beats.

## Development status and continuing the project next year

| Phase | Status and next deliverable |
|---|---|
| 1 · Foundation | Active intake command, private data protection, retained scientific kernels and tests. |
| 2 · Reliable loader | Implemented: discovery, parsing, export-grid and origin checks, gap details, channel coverage and optional native-rate metadata. |
| 3 · Interactive cleaner | Planned – not yet implemented. Verify Streamlit/Plotly dependencies, compare documented NeuroKit2 and SciPy filters, record explicit channel approvals. |
| 4 · Detection | Prototype exists. Planned – not yet implemented: bind detections and diagnostics to an approved filter version. |
| 5 · Manual review | Planned – not yet implemented. Verify Systole editor and bad-segment round trip before selecting the integration. |
| 6 · Exports | Planned – not yet implemented. Validate consecutive beats, fixed phases, exclusions and independent channel status. |
| 7 · Reproducibility | Planned – not yet implemented. JupyterLab demonstration using the same functions, expanded regression tests and final handoff. |

Reproduce intake using the pinned environment. Baseline versions include NumPy 2.2.4, pandas 2.2.3, SciPy 1.15.2 and NeuroKit2 0.2.12. Run the existing tests from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

When changing methods, keep the old parameters and review artifacts, run regression tests and compare peak timing on real reviewed signals. Verify package publisher, release hashes, maintenance, documentation and Python compatibility before adopting new dependencies. The existing suite uses unittest. A switch to pytest and the notebook environment can be evaluated when needed.

## References

The measurement and filter documents above record dataset-specific evidence. The PPG method derives from [Elgendi et al. (2013)](https://doi.org/10.1371/journal.pone.0076585). The proposed editor will be evaluated against the [official Systole documentation](https://www.the-ecg.org/systole/) and [Legrand et al. (2022)](https://doi.org/10.21105/joss.03832).

## Course requirements

Developers maintain reproducible code, meaningful Git history, documentation and method/software citations (15 points). The team documents its measurements, reviews 5–10 publications and prepares a report of up to 20 pages (25 points) covering objectives, literature, methods, protocol, dataset, results/statistics, discussion, conclusions, references and repository link. Every member participates in the PowerPoint presentation of up to 10 minutes (10 points).

Clarify the study design with the instructor. The recommendation is 10–15 measurements in at least two participant groups, or at least 10 participants with three measurements each. Three phases of one recording do not constitute three separate recordings.
