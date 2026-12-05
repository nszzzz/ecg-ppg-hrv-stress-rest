# Raw recording inventory

## Provenance

At Phase 1 intake, `src/` held five CSV files and contained no code or other files. The project directory and its parents had no active Git worktree. The brief's expected count was four. All five exports were retained pending confirmation of the intended study set.

The local [provenance manifest](../data/raw/provenance.json) documents each original filename under `src/`, its new filename under `data/raw/`, the original byte count and pre-move SHA-256. All five digests matched after relocation. IDs 01 through 05 follow alphabetical order of the original filenames. Their only meaning is file identity. The manifest stays with the private measurements because original filenames contain name-like strings.

## File format and channels

Each file contains an identical, single header row followed by eight semicolon-delimited fields per row. All bytes were ASCII-compatible, all numbers used decimal commas where fractional, and every populated field parsed as a finite number. An empty field denotes an unavailable export value. There were no ragged rows, blank rows or embedded metadata records.

| Column in file order | Meaning indicated by the header | Observed numeric representation |
|---|---|---|
| `Temps_s` | Elapsed time in seconds | Decimal, 3 places |
| `Tension_Brute_PPG_V` | Raw PPG voltage, V | Decimal, 4 places |
| `BPM_PPG` | Exported PPG heart rate, beats/min | Integer, nullable |
| `Enveloppe_Superieure_PPG_V` | Upper PPG envelope, V | Decimal, 4 places |
| `Signal_PPG_V` | Exported PPG signal, V (transformation unspecified) | Decimal, 4 places |
| `ECG_Brut_mV` | Raw ECG, labeled mV | Decimal, 2 places |
| `ECG_Filtre_mV` | Filtered ECG, labeled mV | Decimal, 2 places |
| `BPM_ECG` | Exported ECG heart rate, beats/min | Integer, nullable |

All four PPG columns can be blank. Both ECG waveform columns are populated throughout. Voltage units above reproduce header labels. The raw ECG ranges from 169.00 to 3269.20 across the five exports, so interpreting those values as calibrated electrode voltage requires the acquisition settings. The files give no filter coefficients, gain, PPG transformation, BPM algorithm or beat timestamps.

## Timing and coverage

The full-file inspection compared every adjacent timestamp using decimal arithmetic. Every file starts at 0.000 s, with an exact step of 0.001 s and no gaps, duplicates or reversals. ECG and PPG share this **1,000-row/s export grid**. The acquisition rates of the individual sensors, interpolation or resampling procedure, clock synchronization and channel delays are unknown. Millisecond timestamp formatting alone cannot establish millisecond accuracy for a detected beat.

| Recording ID | Export rows | First-to-last span (s) | Rows with raw ECG and PPG | Last PPG time (s) | Blanks per PPG column | Blank ECG BPM rows |
|---|---:|---:|---:|---:|---:|---:|
| 01 | 180,324 | 180.323 | 179,880 | 179.879 | 444 | 6,516 |
| 02 | 180,792 | 180.791 | 180,240 | 180.239 | 552 | 20,232 |
| 03 | 180,756 | 180.755 | 180,620 | 180.619 | 136 | 4,536 |
| 04 | 180,684 | 180.683 | 99,590 | 99.589 | 81,094 | 74,016 |
| 05 | 180,648 | 180.647 | 180,430 | 180.429 | 218 | 18,360 |

Each row counts one exported timestamp. The span is the last timestamp minus the first, so a file with N rows contains N−1 timestamp intervals. All four PPG columns go blank together for one continuous tail per file. Recording 04 loses PPG from 99.590 s onward, leaving part of stress and all of recovery without a pulse waveform. The cause is unknown. The ECG BPM column has gaps even where ECG waveforms are present. Dropping every row with an empty field would discard usable ECG and break the original timeline.

## Implications for Phase 2 and later work

- **Study membership.** Confirm which recordings belong in the study and whether any are repeat exports. The five distinct digests establish five different files.
- **Phase timing.** Seek operator logs or event markers for Stroop onset and offset and confirm the relation of protocol start to export time zero. If only the protocol survives, use configurable nominal boundaries at 60 and 120 s, retain the ±1 s uncertainty and agree how to label the short tail beyond 180 s.
- **Acquisition metadata.** Request native ECG/PPG rates, device and export settings, channel calibration, clock or trigger arrangement, resampling, and prior filtering or delay compensation. Missing metadata can remain explicitly unknown in a loader. It limits later timing and amplitude interpretation.
- **Feasible processing.** The export supports timestamp-based loading, modality-specific availability masks and approximate phase assignment. Later work can evaluate ECG R-peaks and PPG fiducials where each waveform exists, validate them on waveform overlays and retain independent beat sequences. The supplied BPM summaries lack the individual event times needed to reconstruct RR or PP series. Confirm channel timing before interpreting ECG-to-PPG delays.

## Reproducing the inspection

The initial scan checked every field and header and located contiguous missing spans. The read-only command in the [README](../README.md) verifies the same file bytes and summarizes per-channel coverage and timing. It uses Python's configurable CSV reader for the semicolon dialect, exact decimal subtraction for the time steps and SHA-256 over the original bytes. Phase 1 requires no third-party packages. [Python CSV documentation](https://docs.python.org/3.12/library/csv.html) · [Decimal arithmetic](https://docs.python.org/3.12/library/decimal.html) · [File hashing](https://docs.python.org/3.12/library/hashlib.html)
