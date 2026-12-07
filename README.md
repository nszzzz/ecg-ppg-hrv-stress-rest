# BSP · ECG–PPG preprocessing under rest and stress

**Purpose.** Compare variability in electrical heartbeat timing (ECG RR intervals) with variability in peripheral pulse timing (PPG PP intervals). One notebook handles cleaning decisions. Two scripts prepare peak review and export validated intervals. A human must approve the cleaning and verify the beats. Statistical analysis belongs to the analysis team.

## Protocol and recordings

Rest is [0,60) s, computerized Stroop stress is [60,120) s and recovery is [120,180) s, relative to verified recording start. Stroop stimuli occurred approximately every 0.9 s. Preserve post-protocol samples on the original timeline. The five available research CSVs are provided separately from this source-code ZIP. Place them in `data/raw/` to run the notebooks. The reviewed example CSVs start at zero on a 1,000-row/s export grid. Their original filenames may be used directly, or anonymized to stable IDs such as `recording_01` (maintain the original-to-new mapping privately). Native acquisition rates, intersensor delays, calibration and upstream filter settings remain undocumented. Recording 04 has PPG through 99.589 s. Its ECG continues through recovery.

## Repository

| File or directory | Purpose |
|---|---|
| `01_cleaning_review.ipynb` | Inspect ECG above PPG in synchronized 10-second windows; choose and approve a cleaning version |
| `02_peak_detection.py` | Detect candidates, prepare biopeaks inputs and initialize an unreviewed decision log |
| `03_export.py` | Import reviewed peaks, validate consecutive intervals and write the handoff |
| `workflow_io.py` | Shared source, version, checksum and time-grid checks used by both scripts |
| `requirements.txt`, `.gitignore` | Hash-pinned Windows notebook/processing environment and private-file exclusions |
| `data/raw/` | Original semicolon-delimited CSVs, decimal commas, provenance and acquisition records |
| `data/cleaned/<id>/<version>/` | Paired approved waveforms and metadata |
| `data/peaks_auto/<id>/<version>/` | Immutable candidates and editor inputs |
| `data/peaks_reviewed/<id>/<version>/` | Human-edited peaks and review decisions |
| `data/analysis_ready/<id>/<version>/<revision>/` | Interval audit, usable subset and QC snapshot |

Keep local measurements, generated outputs and review annotations in a separate study backup. They are excluded from Git by `.gitignore`; this distribution does not contain the private CSV recordings or any previously reviewed results.

## Installation and launch

On the project computer, open PowerShell:

```powershell
cd C:\PPKE\BSP
.\.venv\Scripts\jupyter-lab.exe 01_cleaning_review.ipynb
```

For a new Windows x64 installation, install 64-bit CPython 3.12 and run these commands from the project root first:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Verified environment versions include NumPy 2.2.4, pandas 2.2.3, SciPy 1.15.2, NeuroKit2 0.2.12, Matplotlib 3.10.1, JupyterLab 4.6.7 and ipywidgets 8.1.9. The project computer also has biopeaks 1.4.4. Biopeaks runs as an external program; the main requirements file has no biopeaks or Qt dependency. On another computer use the official biopeaks release or a separate environment supported by its release. [Jupyter installation](https://jupyter.org/install) · [biopeaks releases](https://github.com/JanCBrammer/biopeaks/releases)

## 1 · Approve the signals

1. Extract the project ZIP and place a measurement CSV in `data/raw/` (create the folder if needed). Keep the original file safe. Optionally rename the CSV to a pseudonymous ID and keep a private mapping to the original filename. Future recordings need the same CSV structure and a verified elapsed-time origin. Rerun the first notebook cell to discover additional files.
2. Select the project kernel and **Run → Run All Cells**. Choose a recording. Use **Previous**, **Next** or the window slider to inspect ten seconds at a time. The default view has **two synchronized plots: selected ECG on top, selected PPG below**, sharing the same 10-second elapsed-time window. Each plot has its own labeled amplitude scale. If needed, use the **Reference** dropdown to show an optional third plot: raw ECG, PPG upper envelope, or the alternating PPG acquisition voltage. References are off by default; they are not interchangeable with the selected signals.
3. Choose ECG and PPG methods independently. **Device output** defaults to `ECG_Filtre_mV` and `Signal_PPG_V` unchanged. The manufacturer/application processing is unknown. The rapidly alternating `Tension_Brute_PPG_V` and the upper envelope are reference channels. PPG alternatives filter the device pulse waveform.
4. Inspect all three phases. NeuroKit ECG uses raw ECG, a fifth-order 0.5 Hz high-pass and 50 Hz powerline smoothing. SciPy ECG uses a fourth-order 0.5–35 Hz Butterworth bandpass with a 50 Hz notch (Q=30) when below Nyquist. NeuroKit Elgendi PPG uses a second-order 0.5–8 Hz bandpass; the narrower SciPy comparison uses 0.5–5 Hz. All additional filters operate on full continuous valid runs. Two-second edge margins are flagged; runs of four seconds or less have no filtered interior. Smoother signals can shift a local peak. Compare timing and morphology.
5. Enter notes and click **Approve & Save**. Copy the version path printed below the button. The button saves the selected waveforms as one version; a missing channel stays missing. Approval applies to the processing choice. Clear notebook outputs before committing or sharing.

## 2 · Detect peaks and review in biopeaks

Run one command below. After all detections finish, biopeaks opens with the first signal and peaks already loaded. Omit the recording ID to work through all paired approvals in filename order, ECG then PPG. The scripts use the latest paired cleaning version for each recording. Older single-channel experiments are outside this workflow.

```powershell
.\.venv\Scripts\python.exe 02_peak_detection.py recording_04
.\.venv\Scripts\python.exe 02_peak_detection.py
```

ECG uses NeuroKit2's neurokit R detector; PPG uses Elgendi systolic peaks. Automatic artifact correction is disabled. Missing rows, timestamp breaks and filter edges interrupt detection. Constant spans, spans under ten seconds, detector failures or runs with no peaks are reported for manual inspection. Check the printed directories and the export frequency. Rerunning reuses the verified bundle and preserves review files.

**Automatic queue (default).** The editor displays ECG above PPG, with synchronized 10-second pages. Use **Previous 10 s** / **Next 10 s** or the Left/Right arrow keys to navigate both signals together. Zoom with the toolbar, click the trace and hover over the beat. Press **D** to delete or **A** to add. **Save and next** writes the displayed channel to its version-specific reviewed CSV and opens the next channel. **Save** stays on the channel. **Skip** advances without saving; closing the window stops the queue. Reopening loads existing reviewed CSVs where available. Saving peaks does not complete the quality decision in steps 4–5 below.

**Manual alternative.** Run `python 02_peak_detection.py --detect-only` in the active project environment to prepare inputs without opening an editor. The following three steps apply to standalone file loading.

1. Launch the external editor (on this computer: `.\.venv\Scripts\biopeaks.exe`). Choose ECG and single-file mode. Select **biosignal → load → Custom**. Open `ecg_signal.csv` in the printed automatic folder. Set biosignal column **2**, header rows **1**, delimiter **comma**, and sampling rate to the printed export grid in Hz. Column 1 is the grid position. Missing grid points have empty signal values.
2. Select **peaks → load** and open the adjacent `ecg_peaks.csv`. Enable **editable**, click the signal plot, zoom and inspect the whole recording. Hover and press **D** to delete or **A** to add a clearly identifiable extremum. To move a point, delete and add it. Keep the continuous timeline; biopeaks segmentation resets the origin.
3. **peaks → save** the result as `ecg_reviewed.csv` in the printed **reviewed** folder. Repeat in PPG mode using `ppg_signal.csv`, `ppg_peaks.csv` and `ppg_reviewed.csv`. Judge the systolic maximum on the PPG signal. ECG and PPG peaks need not coincide. [Official editor guide and CSV format](https://jancbrammer.github.io/biopeaks/user_guide.html)
4. Open the generated `review.json`. Record every questionable stretch, missed or unidentified beat in the appropriate channel's `exclusions`, e.g. an object with `start_s`, `end_s`, and a specific `reason`. Use elapsed seconds, inclusive start and exclusive end. Document unusable phases in the same way. Leave uninspected channels `unreviewed`; use `rejected` with a reason in `notes` for an entirely unusable channel.
5. For a channel you verified, confirm every remaining adjacent pair represents consecutive physiological beats outside the exclusions. Equal peak counts or plausible intervals alone cannot establish this. Use `partial` with exclusions or `approved`, then set `consecutive_beats_verified` to true. Run the following command and paste the corresponding hash into that channel's `reviewed_sha256` after confirming file, recording and version. Retain the automatically supplied identity fields. Repeat after any further edit.

```powershell
.\.venv\Scripts\python.exe 03_export.py recording_04 --hashes
```

## 3 · Export and hand off

```powershell
.\.venv\Scripts\python.exe 03_export.py recording_04
.\.venv\Scripts\python.exe 03_export.py
```

The exporter loads the manual CSVs directly. It validates fingerprints, header, finite unique increasing times, on-grid sample correspondence, signal availability and review decisions. A cleaning change starts a new version and requires fresh detection and review. A channel can proceed independently of a rejected or pending partner.

For each adjacent reviewed pair, the exporter checks the **whole interval**, including both endpoint samples, for missing signal, timestamp gaps, filter exclusions or overlap with a human exclusion. Phase crossings and post-protocol intervals are excluded. Both timestamps and the reason remain in the audit. If a reviewed CSV has an invalid endpoint, correct or exclude the problem in the editor and update the review. No participant final data are generated until a human completes review.

**For the analysis team:** use only `approved_intervals.csv` from the exact current revision printed by the exporter. Previous snapshots remain as historical evidence, including after a review is revoked. Read the matching `quality.json` for channel coverage decisions. Do not reconnect intervals across discarded rows or compute successive-difference metrics across separate stretches. Use common usable times for paired comparisons. Calculate mean HR, SDNN, RMSSD and other justified metrics downstream. Report duration and accepted beat counts for each short 60-second phase.

## Data dictionary

- **Cleaning.** `signal.csv` contains original zero-based `sample_index`, absolute elapsed `time_s`, selected `ecg` (instrument-labeled mV), `ppg` (V), and per-channel `ecg_status`/`ppg_status`. Values are `available` for unchanged device data, `filtered` for newly filtered interiors, `filter_edge`, `too_short` or `missing_input`. The latter two retain empty waveform values. `approval.json` stores recording ID, version, original filename, approval status/time/notes, raw and cleaned SHA-256, measured grid, unknown native rates, software versions, per-channel method/source/additional-filter flag and parameters, flagged regions and timestamp breaks. Region times are seconds; gap entries give the surrounding observed times.
- **Detection.** Each `*_detections.csv` contains recording ID, channel, original row index, elapsed seconds, method, grid Hz and artifact-correction setting. Each editor signal has `grid_index,signal`; inserted grid positions contain blanks. Each candidate or manual peak CSV has one `peaks` column in seconds. Use the original elapsed times for interval calculations. `detection.json` binds cleaning metadata, NeuroKit version, warning ranges/reasons and automatic file hashes.
- **Review.** `review.json` binds recording ID and cleaning version to the detection manifest hash. Each channel records status, consecutive-beat confirmation, hash of the exact reviewed CSV, exclusion ranges/reasons and notes. A peak CSV alone contains no recording identity. The reviewer must open and save it under the correct version.
- **Intervals.** `interval_audit.csv` contains `recording_id,cleaning_version,channel,interval_type,start_index,end_index,start_s,end_s,duration_ms,phase,review_status,usable,exclusion_reason`. Indices identify reviewed endpoint peaks on original rows. RR and PP are independent. Duration is 1,000 times elapsed endpoint difference. Phases are REST, STRESS, RECOVERY, CROSSING or OUTSIDE. The approved CSV has identical columns restricted to usable rows. `quality.json` preserves recording/version, review hash, the full decisions and per-channel counts or pending/rejection notes.

## Methods and course deliverables

[NeuroKit2 methods](https://doi.org/10.3758/s13428-020-01516-y) · [Elgendi PPG detection](https://doi.org/10.1371/journal.pone.0076585) · [SciPy forward/backward filtering](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfiltfilt.html) · [biopeaks](https://jancbrammer.github.io/biopeaks/).

The group documents its own measurements, research question, protocol, preprocessing decisions and citations, reviews 5–10 research publications and maintains meaningful Git history. Code and documentation account for 15 points. The report (25 points, maximum 20 pages) includes objectives, literature, methods, measurement protocol, dataset, results/statistics, discussion, conclusions, references and repository link. Every team member participates in the PowerPoint presentation (10 points, at most 10 minutes). Clarify the study design with the instructor. The recommended configurations are 10–15 measurements in at least two groups or at least 10 participants with three recordings each. Three phases of one recording are conditions within that measurement.
