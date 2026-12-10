# Synchronized ECG and PPG Signal Analysis for Heart Rate Variability Assessment Under Stress and Resting Conditions

How closely does the timing of a peripheral pulse track the timing of the heartbeat during rest, a mental task and recovery? In this Biomedical Signal Processing (BSP) course project, we compare two signals recorded during the same session. The electrocardiogram (ECG) measures cardiac electrical activity. The time between successive R-peaks gives an RR interval. Photoplethysmography (PPG) measures optical changes associated with peripheral blood volume. The time between successive systolic pulse peaks gives a pulse-to-pulse (PP) interval.

Heart rate variability (HRV) describes beat-to-beat variation in cardiac intervals. Autonomic regulation of the sinus node is one reason these intervals can change during mental work, even when average heart rate changes little. Pulse rate variability (PRV) includes an additional timing component. If one pulse takes longer than the previous one to reach its peripheral maximum, the PP interval changes relative to the corresponding RR interval. Our aim is to describe within-recording changes and assess when the two signals support comparable estimates. This small, fixed-order course experiment supports exploratory comparisons. [1], [3], [5], [7]

## Scientific rationale

**Why a Stroop task?** Naming the ink color of an incongruent word, such as “red” printed in blue, requires suppressing the familiar response of reading the word. Stroop demonstrated that the conflicting word delayed color naming [2]. A computerized version lets an experimenter introduce this attentional demand at a specified point during a recording. Karthikeyan and colleagues recorded ECG throughout a Stroop experiment and examined time- and frequency-domain features for sensitivity to task-related stress [4]. Correia and colleagues used a Stroop task with simultaneous ECG and earlobe PPG. Several pulse-derived measures changed during the task, yet agreement with ECG depended on the measure [3]. These studies motivate our choice of task. They do not establish which participants experienced stress in our session.

**Why measure both signals at once?** Simultaneous recordings allow comparisons during the same physiological transition. Correia et al. found moderate or good agreement for mean interbeat interval and SDNN, but poor agreement for RMSSD, in both rest and task conditions [3]. Singstad et al. compared finger PPG with ECG during rest, mild mental stress and mild exercise. Estimates were feasible during rest and mental stress and could show large errors during exercise. Their results depended on artifact handling and on the point selected on the pulse waveform. They tested the pulse foot and maximum slope, whereas this project marks the systolic peak [5]. Agreement in average rate therefore gives little assurance that successive interval differences agree.

**Why one minute per phase?** The original plan allowed about five minutes each for separately measured Rest, Stroop Stress and Recovery, following the established convention for short-term HRV [1]. Available measurement time led the team to shorten the phases and retain all three in one continuous session. In resting recordings, Munoz et al. compared short excerpts with longer reference segments. RMSSD generally agreed better at shorter durations than SDNN, and agreement improved with longer observation [6]. SDNN includes variability over the whole observation period, so shortening it removes opportunities to observe slower fluctuations [7]. Sixty seconds was a practical compromise for exploratory time-domain analysis. Evidence from resting excerpts gives limited guidance about a minute that includes the onset or offset of a stressor.

## Measurement protocol and recordings

Each session comprised one continuous synchronized ECG–PPG recording lasting approximately 180 seconds. Time is relative to the start of the recording. The protocol placed task onset at exactly 60 s and recovery onset at 120 s.

| Phase | Elapsed time | Duration | Intended condition |
|---|---|---:|---|
| Rest | 0 ≤ t < 60 s | 60 s | Resting baseline |
| Stroop Stress | 60 ≤ t < 120 s | 60 s | Mental workload during a computerized Stroop task |
| Recovery | 120 ≤ t < 180 s | 60 s | Observation after the task ended |

The local data directory contains **11 raw CSVs**, `recording_01` through `recording_11`. Their final timestamps range from 180.287 to 180.791 s. Post-protocol rows remain in the signal files. The saved preliminary analysis covers **five recording IDs**. Recording IDs identify files. A participant-to-recording mapping would be needed to establish the number of independent participants.

Both channels share an elapsed-time column. The cleaning metadata for the 11 files report a 1 ms export grid (1,000 rows/s). This establishes row alignment, while native sampling rates, acquisition-clock synchronization, interchannel latency, device model, sensor placement, gain and calibration remain undocumented. The records also do not establish final Stroop stimulus spacing, detailed participant instructions or an independent check of stress induction. Phase labels describe the intended protocol.

### What the original CSV contains

The acquisition export uses a semicolon delimiter and a decimal comma. Import it directly so that blanks retain their meaning as missing observations. Units below follow the instrument headers.

| Original field | Interpretation and use |
|---|---|
| `Temps_s` | Elapsed seconds shared by all columns |
| `ECG_Brut_mV` | Original ECG waveform, labeled mV. Input for alternative ECG filters |
| `ECG_Filtre_mV` | ECG already filtered by the acquisition workflow. Default ECG for review |
| `Tension_Brute_PPG_V` | Original PPG acquisition voltage. Available as a visual reference |
| `Enveloppe_Superieure_PPG_V` | Upper-envelope reference for the PPG acquisition voltage |
| `Signal_PPG_V` | Processed pulse waveform. Default PPG for review and input for further PPG filtering |
| `BPM_ECG`, `BPM_PPG` | Device-derived rate estimates. The project computes intervals from waveform peaks |

Here “raw file” means the original export. It already contains processed channels. The upstream ECG filter and the hardware or software steps that produced the PPG envelope and pulse waveform are incompletely documented.

## Reproducing the processing workflow on Windows

Run the following PowerShell commands from the project directory. On the configured project computer, start at step 1. For a new installation, use 64-bit CPython 3.12 and create the environment once. The root requirements pin versions and wheel hashes for the notebook and scientific stack. Calling the environment's executables directly avoids a separate activation step.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

The paired editor imports biopeaks and PySide6 in the **same Python environment** as the detection script. The project computer has biopeaks 1.4.4. On a new computer, the root requirements alone provide detection and export. To enable the paired editor, install its separately distributed dependency and check the environment again. This additional installation is outside the root hash lock. [Official biopeaks package](https://pypi.org/project/biopeaks/1.4.4/) · [Jupyter installation](https://jupyter.org/install) · [ipywidgets documentation](https://ipywidgets.readthedocs.io/)

```powershell
.\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple "biopeaks==1.4.4"
.\.venv\Scripts\python.exe -m pip check
```

### 1. Inspect both signals and approve the processing choice

Place the original CSV in `data/raw/`. Use a stable stem such as `recording_12` for a new file and keep any identity mapping private. Confirm that zero on the recording clock corresponds to protocol start. Launch the notebook, select the project Python kernel and choose **Run → Run All Cells**.

```powershell
.\.venv\Scripts\jupyter-lab.exe 01_cleaning_review.ipynb
```

Choose the recording. **ECG appears above PPG** with independent amplitude scales and the same ten seconds of elapsed time. Move through the protocol using **Previous**, **Next** or the window slider. The optional reference plot shows raw ECG, the PPG envelope or acquisition voltage. Compare whether a proposed filter preserves the timing and shape of identifiable beats, especially in difficult sections.

| Notebook choice | ECG | PPG |
|---|---|---|
| Device output (default) | Keep the exported filtered ECG unchanged | Keep the exported pulse waveform unchanged |
| NeuroKit2 | From raw ECG, fifth-order 0.5 Hz high-pass and 50 Hz powerline cleaning | From device pulse waveform, Elgendi second-order 0.5–8 Hz bandpass |
| SciPy bandpass | From raw ECG, fourth-order 0.5–35 Hz Butterworth bandpass, with a 50 Hz notch (Q = 30) when below Nyquist | From device pulse waveform, second-order 0.5–5 Hz Butterworth bandpass |

Additional filters operate on complete continuous valid runs, including data beyond the visible window. Missing values and timestamp gaps split the runs. SciPy applies forward–backward filtering. Both additional methods flag two seconds at each run edge. Runs of four seconds or less have no usable filtered interior. Selecting device output performs no additional filtering. The notebook derives the export rate from timestamps and checks grid consistency. [9] · [SciPy filtering documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfiltfilt.html)

Select a method for each channel, enter the reason in **Notes**, then click **Approve & Save**. The resulting `signal.csv` retains original sample indices, elapsed times, both selected waveforms and per-channel quality flags. The adjacent `approval.json` records sources, filter parameters, missing or edge regions, timing gaps, software versions and file fingerprints. A new approval creates a new cleaning version. Detection and export select the latest paired version for each recording.

### 2. Detect candidates and correct peaks in biopeaks

To prepare all approved recordings and open the review queue, run the first command. To work on one recording, use the second command instead.

```powershell
.\.venv\Scripts\python.exe 02_peak_detection.py
.\.venv\Scripts\python.exe 02_peak_detection.py recording_04
```

The detector uses the selected ECG with `nk.ecg_peaks(method="neurokit")` and the selected PPG with `nk.ppg_peaks(method="elgendi")`. Both calls disable automatic artifact correction. Detection runs separately on finite, contiguous samples marked `available` or `filtered`. The script logs short runs (under ten seconds), constant runs, empty detections and handled detector failures in `detection.json`. It writes original-row candidate tables, one-column peak-time files and full-timeline editor inputs under `data/peaks_auto/`. [9], [10]

1. The queue opens after detection, one recording at a time. Both waveforms and their peaks appear together, ECG above PPG. **Previous 10 s** and **Next 10 s** (or Left/Right) move both panels through the protocol. A resumed review opens saved peak lists where available.
2. Click the panel to edit and hover over the waveform. Press **D** to delete a false marker or **A** to add a clearly identifiable missing peak. To move a marker, delete it and add it at the observed extremum. Inspect the ECG R-wave and the PPG systolic maximum independently. The peripheral pulse follows cardiac electrical activation, and a secondary PPG maximum can look like an extra beat.
3. **Save** writes both lists independently to `ecg_reviewed.csv` and `ppg_reviewed.csv` in the printed review directory. **Save and next** advances to the next recording, and **Save and finish** ends the queue. **Skip** advances without saving the current edits. A save writes the current lists even if a channel still needs inspection.
4. Where noise obscures a beat, leave its position unresolved. Record the unreliable time range in that channel's `exclusions` array in the version's `review.json`, with numeric `start_s`, `end_s` and a descriptive `reason`. This lets the exporter reject overlapping intervals even if their lengths look plausible. A comment in the notebook's Notes field alone does not exclude an interval. Review omissions can substantially affect successive-difference statistics [8].

**Standalone biopeaks option.** Add `--detect-only` to the detection command to prepare files without opening the paired editor. In standalone biopeaks, choose the channel and single-file mode. Load its `*_signal.csv` as **Custom**, signal column 2, one header row, comma delimiter, using the printed export rate. Load the corresponding `*_peaks.csv`, enable editing and save the corrected list to the channel's reviewed path above. Preserve the full elapsed-time origin throughout. [Official biopeaks user guide](https://jancbrammer.github.io/biopeaks/user_guide.html)

### 3. Export RR and PP intervals

```powershell
.\.venv\Scripts\python.exe 03_export.py recording_04
```

Omit `recording_04` to export all recordings with paired cleaning approvals. The exporter reads the saved `peaks` column (elapsed seconds) directly for each channel. No hand-edited approval status, `consecutive_beats_verified` setting or copied SHA-256 is required. A missing list or one containing fewer than two peaks yields no intervals for that channel. Invalid peak files, including duplicate times or peaks off the original sample grid, raise an error.

Adjacent saved ECG peaks yield RR intervals, and adjacent saved PPG peaks yield PP intervals. Duration in milliseconds is `1000 × (end_s − start_s)`. Both endpoints must lie in the same protocol phase for inclusion. For example, a pair ending at exactly 60 s and starting before 60 s is marked `CROSSING`. Intervals wholly after the protocol are `OUTSIDE`.

For each pair the exporter tests for timestamp gaps, missing waveform samples, unusable sample flags over the interval including its endpoints, and overlap with documented channel exclusions. It flags durations below 300 ms or above 2,000 ms. It also examines up to five neighboring intervals on either side. When at least three same-phase neighbors have lengths within 300–2,000 ms, it flags a duration below 0.55 or above 1.6 times their median. These are practical screening rules. A missed beat may still produce an interval within both limits.

| File in the printed export revision | What to use it for |
|---|---|
| `interval_audit.csv` | Every candidate interval, including phase crossings and rejected rows. Inspect reasons and continuity here |
| `approved_intervals.csv` | Rows with `usable=True` after automatic screening. Human verification of every consecutive physiological beat is **not certified** by this filename |
| `quality.json` | Per-channel availability and counts, validation scope and input fingerprints for this revision |

The two tables use the same schema. `recording_id` and `cleaning_version` identify the input. `channel` and `interval_type` distinguish ECG/RR from PPG/PP. `start_index` and `end_index` identify endpoint rows in the original recording. `start_s`, `end_s` and `duration_ms` retain the timing. `phase` gives the condition or boundary label. `review_status=saved_reviewed_peaks` identifies the source. `usable` and `exclusion_reason` give the screening decision and its causes. Changed inputs or exporter code produce a new revision. Hand over all three files from the same revision.

## HRV and PRV Analysis

The repository includes an implemented descriptive analysis, a notebook and saved preliminary tables and figures. Analyze (`analysis/run_analysis.py` and `analysis/04_analysis.ipynb`). Use the accepted intervals to calculate mean rate, SDNN and RMSSD for each available recording/channel/phase; create quality reports, exploratory phase comparisons, matched-time sensitivity tables and figures. **No source peak or interval files are changed by the analysis.**

The title `approved_intervals.csv` is inherited from the export workflow: **approved means passed automated plausibility screening**, not final certification of physiological peak accuracy. Although saved reviewed peak CSVs exist, the supplied `review.json` files still describe channels as `unreviewed`. **TODO (peak-review teammate):** Confirm whether both channels were manually inspected and corrected for all 11 recordings, and update the review metadata or describe the actual extent of review. Until then, do not claim a completed beat-by-beat review.

Use the shared Python environment from the [Windows setup](#reproducing-the-processing-workflow-on-windows). From the project root, run the script or open the notebook. The notebook also calls the analysis and displays its outputs.

```powershell
.\.venv\Scripts\python.exe analysis/run_analysis.py
.\.venv\Scripts\jupyter-lab.exe analysis/04_analysis.ipynb
```

| Per-recording, per-phase metric | Calculation and interpretation |
|---|---|
| Mean heart rate or pulse rate (beats/min) | 60,000 divided by the mean retained interval in ms, using RR for heart rate and PP for pulse rate |
| SDNN (ms) and its pulse-interval analogue | Sample standard deviation of retained intervals (denominator *n* − 1). The physiological term SDNN assumes normal-to-normal beats. The script does not classify sinus beats |
| RMSSD (ms) | Square root of the mean squared difference between successive intervals. Only retained pairs sharing the same endpoint peak contribute. An unavailable estimate stays missing |

The script summarizes **Stress minus Rest** and **Recovery minus Stress** within recordings. **Recovery minus Rest** is a further comparison that can be calculated from the phase table. It also compares ECG and PPG summaries within the same recording and phase. `phase_metrics_all.csv` retains available descriptive metrics, `method_comparison_qc.csv` records screening decisions, and `method_comparison_provisional.csv` retains eligible pairs. The figures and phase differences are exploratory. Formal agreement estimates and participant-level hypothesis tests would require independently verified pairs and an established participant mapping.

### Results from the current 11 exports

The current descriptive analysis uses **4,910 automatically accepted intervals from 5,055 audited candidate intervals**, leaving **145 flagged interval records**. This count refers to interval rows across both channels, not participants or seconds.

Across the 11 recording IDs, **ECG-derived mean heart rate increased from REST to STRESS in all 11**, by an average of approximately **9.24 bpm** (recording-level descriptive mean). The ECG rate then decreased from STRESS to RECOVERY in all 11, by approximately **13.20 bpm on average**. This is compatible with a response to the task, but cannot establish stress causality or control for fixed task order.

The ECG and PPG channels often have similar average rates while showing substantial differences in RMSSD. This matters because a small pulse-timing error can create a large successive-interval difference. The data also contain important quality concerns: recording 04 has no usable PPG recovery intervals and a large ECG–PPG mean-rate mismatch in REST/STRESS; other recordings have RMSSD mismatches or incomplete phase coverage. The complete flag list is available in `analysis/results/method_comparison_qc.csv`. **Do not remove discrepant measurements merely because they are unexpected**; inspect reviewed peaks and original signals where possible, or report unresolved uncertainty.

**Field note — recording 06:** During collection, the team needed to reposition the PPG sensor several times and observed a noisy ECG trace. In the exported analysis, STRESS has **44.34 s accepted ECG coverage** versus **59.66 s PPG coverage**, and ECG/PPG RMSSD differs by approximately **74.87 ms**, although their mean rates differ by less than 1 bpm. The cleaned waveforms from **75–85 s** also show a visibly noisy ECG and more recognizable PPG pulse peaks. These are screening and visual observations, not proof of a particular cause. The two figures and their interpretation are included in [Results and Interpretation](RESULTS_AND_INTERPRETATION.md#recording-06-a-closer-look). Avoid including identifying participant details in a public repository.

The main analysis compares the same named phases but the accepted ECG and PPG intervals may cover different seconds. The extra matched-time analysis retains only complete accepted intervals within time ranges covered by both channels, which is an important sensitivity check but not a substitute for confirming hardware synchronization and reliable peak annotations.

We do not report diagnostic sensitivity, clinical cutoffs, p-values, or formal Bland–Altman limits in this exploratory dataset.

For a fuller explanation of the numbers, plots, formulas and limitations, see **[Results and Interpretation](RESULTS_AND_INTERPRETATION.md)**. This document is intended as a guide for the academic report and for anyone exploring the repository.

One-minute epochs capture few slow fluctuations, RMSSD also depended on correctly identified successive beats. Five-minute norms and conventional frequency-domain interpretations, especially low-frequency power, cannot be transferred directly to these task phases [1], [6], [7].

## Repository structure

```text
01_cleaning_review.ipynb   Interactive signal selection, filtering and approval
02_peak_detection.py      Candidate detection and paired biopeaks editing
03_export.py              Interval construction, screening and revisioned export
workflow_io.py            Shared recording selection, file integrity and grid checks
requirements.txt          Hash-pinned Windows environment for preprocessing and analysis
.gitignore                Excludes local data, reports, analysis inputs and environment
README.md                 Protocol, processing and handoff guide
data/                     Private local working data
  raw/                    Original acquisition CSVs
  cleaned/                Approved waveforms and processing metadata by ID/version
  peaks_auto/             Candidates, editor signals and detector warnings
  peaks_reviewed/         Saved peak lists and channel-specific exclusions
  analysis_ready/         Audit, screened intervals and quality by ID/version/revision
analysis/
  run_analysis.py         Reproducible descriptive calculations
  04_analysis.ipynb       Interactive walkthrough and figures
  results/                Saved tables, figures and quality interpretation notes
reports/                  Local historical preprocessing and quality-control material
```

## References

1. Task Force of the European Society of Cardiology and the North American Society of Pacing and Electrophysiology (1996). [Heart rate variability: standards of measurement, physiological interpretation, and clinical use](https://doi.org/10.1161/01.CIR.93.5.1043). *Circulation*, 93, 1043–1065.
2. Stroop, J. R. (1935). [Studies of interference in serial verbal reactions](https://doi.org/10.1037/h0054651). *Journal of Experimental Psychology*, 18, 643–662.
3. Correia, B., Dias, N., Costa, P., and Pêgo, J. M. (2020). [Validation of a wireless Bluetooth photoplethysmography sensor used on the earlobe for monitoring heart rate variability features during a stress-inducing mental task in healthy individuals](https://doi.org/10.3390/s20143905). *Sensors*, 20, 3905.
4. Karthikeyan, P., Murugappan, M., and Yaacob, S. (2014). [Analysis of Stroop color word test-based human stress detection using electrocardiography and heart rate variability signals](https://doi.org/10.1007/s13369-013-0786-8). *Arabian Journal for Science and Engineering*, 39, 1835–1847.
5. Singstad, B.-J., et al. (2021). [Estimation of heart rate variability from finger photoplethysmography during rest, mild exercise and mild mental stress](https://doi.org/10.2478/joeb-2021-0012). *Journal of Electrical Bioimpedance*, 12, 89–102.
6. Munoz, M. L., et al. (2015). [Validity of (ultra-)short recordings for heart rate variability measurements](https://doi.org/10.1371/journal.pone.0138921). *PLOS ONE*, 10, e0138921.
7. Shaffer, F., and Ginsberg, J. P. (2017). [An overview of heart rate variability metrics and norms](https://doi.org/10.3389/fpubh.2017.00258). *Frontiers in Public Health*, 5, 258.
8. Peltola, M. A. (2012). [Role of editing of R–R intervals in the analysis of heart rate variability](https://doi.org/10.3389/fphys.2012.00148). *Frontiers in Physiology*, 3, 148.
9. Makowski, D., et al. (2021). [NeuroKit2: A Python toolbox for neurophysiological signal processing](https://doi.org/10.3758/s13428-020-01516-y). *Behavior Research Methods*, 53, 1689–1696.
10. Elgendi, M., Norton, I., Brearley, M., Abbott, D., and Schuurmans, D. (2013). [Systolic peak detection in acceleration photoplethysmograms measured from emergency responders in tropical conditions](https://doi.org/10.1371/journal.pone.0076585). *PLOS ONE*, 8, e76585.
