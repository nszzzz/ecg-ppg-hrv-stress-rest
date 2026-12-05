# BSP 2026 · ECG and PPG under rest and stress

## Project overview

This Biomedical Signal Processing course project prepares synchronized electrocardiogram (ECG) and photoplethysmogram (PPG) recordings for a teammate studying heart rate variability (HRV) and pulse rate variability (PRV). Phase 1 provides a raw-file inventory, integrity verification and a read-only inspection command. Five exports were present at intake. The brief described four available recordings and ten eventually expected. Study inclusion needs confirmation.

## Experimental protocol

| Elapsed time | Condition |
|---|---|
| 0–60 s | Rest |
| 60–120 s | Computerized Stroop task, with a new stimulus approximately every 0.9 s |
| 120–180 s | Recovery |

Acquisition continued through both manual transitions. The 60 s and 120 s boundaries each have approximately ±1 s uncertainty. The CSVs contain elapsed time only, with no task markers. Each export extends slightly beyond 180 s.

## Repository structure

```text
README.md
.gitignore                      Local measurements and generated files to exclude
src/inspect_recordings.py       Read-only Phase 1 inventory check
docs/data_description.md        Column dictionary, coverage and unresolved metadata
data/raw/                       Local original file contents under neutral filenames
    provenance.json             Original and current paths, byte counts and SHA-256
    recording_01.csv … recording_05.csv
```

Later phases will add `config/` for recording settings, `data/cleaned/` for signal-level exports, `data/analysis_ready/` for reviewed beat and interval tables, `reports/quality_control/` for diagnostics, and `notebooks/` for the review notebook.

## Installation and usage

From the project root on Windows, use Python 3.12. The verification command was tested with CPython 3.12.3 and uses the standard library only.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe src/inspect_recordings.py
```

With Python 3.12 already available, `python src/inspect_recordings.py` runs the same check directly. It compares all local CSVs with the intake manifest, verifies each file's size and SHA-256, then reports row counts, timestamp steps, blank counts and last available timestamps by column. A missing file, unexpected CSV or changed digest raises an error. The local raw folder and manifest must be available to reproduce the inspection.

## Data processing workflow

| Phase | Deliverable | Status |
|---|---|---|
| 1 | Original file inventory, checksums, timing and channel coverage | Implemented |
| 2 | Shared loader, metadata checks and configurable phase windows | Planned |
| 3 | Signal cleaning and ECG R-peak and PPG fiducial detection | Planned |
| 4 | Automatic quality flags, diagnostic plots and manual review | Planned |
| 5 | Signal and interval exports with a review notebook | Planned |
| 6 | Reproducibility checks, final documentation and handoff | Planned |

## Output data format

The planned cleaned signal tables will retain recording ID, elapsed time, sample position, per-channel values, phase labels and uncertainty, quality flags and processing version. The planned beat tables will retain ECG R-peak and PPG fiducial positions and times, successive ECG (RR) and pulse (PP) intervals in milliseconds, phase, artifact or exclusion flags, review status and configuration. Each channel will keep its own detections. Optional beat matches will identify paired events where timing supports the link.

## Quality control

Phase 1 establishes file integrity and structural coverage. Later checks will flag missing spans, questionable detections and intervals crossing uncertain phase boundaries. A reviewer will inspect signal traces with detection overlays and record decisions separately from automatic flags. Missing PPG in recording 04 makes recovery-phase pulse intervals unavailable for that recording.

## Continuing the project

1. **Add recordings.** Keep new originals in private storage. Assign the next unused recording ID, preserve the extension, and append the original path, current path, byte size and pre-transfer SHA-256 to the local manifest. Preserve previous entries. On Windows, `Get-FileHash -Algorithm SHA256` computes the digest. A recording ID alone establishes no participant identity.
2. **Inspect and process.** Run the Phase 1 command above and compare coverage with the [data description](docs/data_description.md). The preprocessing entry point will be documented here when implemented.
3. **Review quality.** Today the inspection prints its results to the terminal. Once Phase 4 is available, review each recording under `reports/quality_control/` and retain both automatic flags and manual decisions.
4. **Locate exports.** Phase 5 will write time-aligned signals to `data/cleaned/` and beat and interval tables to `data/analysis_ready/`. Those outputs become available after processing and review.
5. **Continue the analysis.** The analysis teammate can use reviewed RR intervals for HRV and reviewed PP intervals for PRV, respecting modality coverage, phase uncertainty and exclusion flags. Statistical comparisons belong to the downstream analysis.
