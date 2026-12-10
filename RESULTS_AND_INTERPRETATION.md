# Results and interpretation — ECG and PPG during rest, a Stroop task and recovery

*Descriptive results from the 11-recording analysis*

This is our guide to what came out of the analysis. It describes **what we measured**, **what the numbers show**, and **where we need to be careful**. It is not a clinical assessment or a claim that the Stroop task caused a particular physiological change.

The main scripts and raw-data processing are described in [README.md](README.md). The numbers below come from the saved 11-recording analysis outputs. 

## 1. What data did we analyse?

We have **11 recordings from 11 different participants**. Each recording covers about three minutes. Each recording contains ECG and PPG measured during three consecutive one-minute phases:

| Phase | Time | Activity |
|---|---|---|
| REST | 0–60 s | Resting baseline |
| STRESS | 60–120 s | Computerized Stroop colour-word task |
| RECOVERY | 120–180 s | Period after the task ended |

Across both channels, the exporter audited **5,055 interval rows**, accepted **4,910**, and flagged **145**. These are counts of *interval records*, not heartbeats from different people.

We use the saved peak files, followed by automatic interval screening. Files called `ecg_reviewed.csv` and `ppg_reviewed.csv` are present, but the saved `review.json` metadata still says `unreviewed`. The team believes the signals were manually inspected, but the files do not establish how thoroughly this was done.

> **TODO — teammate responsible for peak review:** Please confirm whether **ECG and PPG were both manually inspected for all 11 recordings**, whether false/missing peaks were corrected, and whether noisy periods were excluded. Update this paragraph and the review metadata if appropriate. Until confirmed, do not describe the peaks as fully manually validated.

Accepted rows passed automatic quality screening but that does not prove every ECG beat is a normal sinus beat.

## 2. What did we calculate?

We first measured time between consecutive ECG R-peaks (**RR intervals**) and consecutive PPG pulse peaks (**PP intervals**). We then calculated the same three descriptive metrics for each channel and phase.

Let \(I_1,I_2,\ldots,I_n\) be the accepted intervals in milliseconds and \(\bar I\) their mean.

**Mean rate (beats/min)** — average heart rate for ECG or pulse rate for PPG:

\[
\text{Mean rate}=\frac{60,000}{\bar I}
\]

**SD of accepted intervals (ms)** — how spread out the intervals are; reported as SDNN-style for ECG and the corresponding pulse-interval SD for PPG:

\[
\text{SD}=\sqrt{\frac{\sum_{i=1}^n(I_i-\bar I)^2}{n-1}}
\]

**RMSSD (ms)** — how much consecutive intervals change from one beat to the next:

\[
\text{RMSSD}=\sqrt{\frac{1}{K}\sum_{(i,i+1)\in S}(I_{i+1}-I_i)^2}
\]

Here, \(S\) includes **only genuinely consecutive retained intervals** that share a peak, and \(K\) is the number of such pairs. If an interval is rejected, the program does not connect the measurements on either side of the gap. If there are no consecutive accepted pairs, RMSSD is left missing.

For **phase changes**, the code subtracts the earlier phase from the later one. For example:

\[
\Delta\text{Rate}_{\text{STRESS-REST}}=\text{Rate}_{\text{STRESS}}-\text{Rate}_{\text{REST}}
\]

A positive change means the metric was larger during STRESS. A negative change means it was smaller. We summarize these changes across recording IDs using their **mean, median and count of positive changes**. The median is helpful when a few recordings have unusually large values.

**Important distinction:** The formulas are standard, but the retained ECG intervals have not been independently classified as normal-to-normal (NN) sinus intervals. It is therefore more accurate to call these *exploratory RR-interval variability estimates* than fully validated clinical SDNN/RMSSD. The corresponding PPG variability is **PRV**, not ECG HRV. Also, each phase lasts only 60 seconds, shorter than conventional five-minute HRV recordings (Kindly refer to the [README.md](README.md) for details on this ) .

## 3. What happened during the Stroop task?

### Average heart rate: the strongest finding

From REST to STRESS, ECG-derived mean heart rate increased in **11/11 recordings**. The average change was **+9.24 bpm**, with a median change of **+11.10 bpm**. From STRESS to RECOVERY, it decreased in **11/11 recordings** (average **−13.20 bpm**). On average, RECOVERY was about **3.96 bpm below REST**, so it would be inaccurate to say everybody returned *exactly* to their baseline.

PPG-derived mean pulse rate generally showed the same direction: **9/11** recordings increased from REST to STRESS (mean change **+6.11 bpm**). The PPG recovery comparison includes **10 recordings**, because recording 04 has no usable PPG RECOVERY intervals.

![ECG mean rate by phase](analysis/results/fig_01_ecg_mean_rate.png)

*Figure: ECG mean-rate patterns across the three phases. See `phase_metrics_all.csv` and `phase_change_summary.csv` for the underlying values.*

**Our interpretation:** The task period was associated with a higher ECG heart rate, followed by a lower rate during recovery. This is compatible with increased workload during the Stroop task, but the three phases always happened in the same order. We did not independently measure perceived stress, breathing, movement or anticipation, so we should not describe this as proven stress causation.

### Variability: more mixed than mean rate

ECG RMSSD decreased from REST to STRESS in **9/11 recordings**, with a **median change of −12.67 ms**. Its *mean* change was only **−3.40 ms**, mainly because recordings 06 and 11 showed large increases. ECG interval SD (SDNN-style) decreased in **7/11 recordings**, with a median change of **−5.30 ms**.

From STRESS to RECOVERY, ECG RMSSD increased in **10/11 recordings** (mean change **+27.29 ms**). This pattern could be consistent with greater short-term variation after the task, but we have to consider missing intervals, noisy peaks, short recording duration and the unusual recordings.

PPG gives a different picture: PPG RMSSD **increased during STRESS in 8/11 recordings** (median change **+22.07 ms**). This is one reason not to assume that pulse timing and ECG beat timing are interchangeable. PPG pulse timing can be affected by peripheral physiology and by where the software places a pulse peak.

![Median RMSSD across phases](analysis/results/fig_02_rmssd_ms_medians.png)

*Figure: Median accepted-interval RMSSD estimates by phase and channel. These are exploratory measurements, not clinical reference values.*

### Overview of the main phase changes

Values are in bpm for rate and milliseconds for SD/RMSSD. **Mean** and **median** refer to changes calculated per recording, not one pooled interval dataset.

| Signal | Metric | STRESS − REST mean | STRESS − REST median | Increased during STRESS | RECOVERY − STRESS mean | RECOVERY − STRESS median |
|---|---|---:|---:|---:|---:|---:|
| ECG | Mean heart/pulse rate (bpm) | +9.24 | +11.10 | 11/11 | -13.20 | -12.94 |
| PPG | Mean heart/pulse rate (bpm) | +6.11 | +10.57 | 9/11 | -12.67 | -10.50 |
| ECG | Interval SD (ms; SDNN-style) | -1.09 | -5.30 | 4/11 | +30.32 | +38.18 |
| PPG | Interval SD (ms; SDNN-style) | +12.38 | +12.40 | 9/11 | +7.14 | +5.43 |
| ECG | RMSSD (ms) | -3.40 | -12.67 | 2/11 | +27.29 | +31.41 |
| PPG | RMSSD (ms) | +24.03 | +22.07 | 8/11 | -9.50 | +10.02 |

For all three comparisons, including RECOVERY − REST, see [`phase_change_summary.csv`](analysis/results/phase_change_summary.csv).

## 4. How close were ECG and PPG?

The regular phase analysis uses all accepted ECG and PPG intervals from each named phase, even when the channels have usable data at slightly different seconds. We also ran a **matched-time check** that only keeps complete accepted intervals in periods where both signals have usable data. This is a fairer time comparison, **not** proof that their clocks or individual peaks line up perfectly.

Out of 33 possible recording–phase comparisons, **32** have results for both channels. In these 32 comparisons:

| Comparison | Regular phase analysis | Matched-time check |
|---|---:|---:|
| Median absolute ECG–PPG mean-rate difference | **0.65 bpm** | **0.47 bpm** |
| Median absolute ECG–PPG RMSSD difference | **24.57 ms** | **20.95 ms** |
| RMSSD differences larger than 50 ms | **13/32** | **13/32** |

In the regular analysis, **27/32** matched phase pairs have an absolute average-rate difference below 5 bpm. However, the variability differences are often much larger.

![ECG–PPG mean-rate difference](analysis/results/fig_03_rate_difference.png)

![ECG–PPG RMSSD difference](analysis/results/fig_03_rmssd_difference.png)

**Our interpretation:** ECG and PPG often provide similar *average rates*, but that does **not** mean they provide the same beat-to-beat variability. A misplaced or missed peak can affect RMSSD dramatically even when mean rate barely changes. We therefore cannot claim that the two methods are fully interchangeable based on these results.

## 5. Recordings to discuss

| Recording | What stood out | What it means for interpretation |
|---|---|---|
| **04** | PPG was missing during RECOVERY. At REST its mean rate was about **57.3 bpm higher than ECG**, and during STRESS about **31.4 bpm higher**. PPG STRESS had only **38.5 s** of accepted coverage. | PPG estimates for this recording are particularly uncertain. We do not fill in missing RECOVERY values. |
| **06** | During acquisition, we repeatedly adjusted the PPG sensor and noticed a noisy ECG. During STRESS, ECG accepted coverage was **44.34 s** and PPG accepted coverage was **59.66 s**. RMSSD differed by about **74.87 ms** despite similar average rates. | This links a lab difficulty with a numerical quality concern, but does not prove what caused it. |
| **11** | ECG–PPG RMSSD differed by roughly **110 ms at REST**, **123 ms during STRESS**, and **150 ms during RECOVERY**. PPG RECOVERY coverage was only **35.5 s**. | We should avoid presenting its variability estimates as especially reliable without further peak verification. |

For recording 06, we also noted the participant's skin pigmentation. That was an informal observation, **not** a measured or controlled variable, and it does not establish a cause of the noise or PPG adjustments.

The QC thresholds are only prompts for closer inspection. They are **not medical cutoffs** and we have not automatically removed entire recordings just because a value looks unusual.

### Recording 06: a closer look

We added two plots because the team noticed problems with this recording while collecting it. The PPG sensor needed several adjustments, and the ECG looked noisy on the equipment.

![Recording 06: accepted signal coverage and RMSSD](analysis/results/recording_06_comparison.png)

*Figure: Accepted ECG and PPG interval coverage (left), and their RMSSD estimates (right) in each phase.*

During STRESS, only **44.34 s of ECG intervals** passed the screening checks, compared with **59.66 s for PPG**. ECG RMSSD was **113.49 ms** and PPG RMSSD was **38.63 ms**. Their mean rates were much closer: **82.55** and **83.47 bpm**, respectively. This is a useful example of why agreement in average rate is not enough to establish agreement in variability.

![Recording 06: ECG and PPG waveform from 75–85 seconds](analysis/results/recording_06_waveforms.png)

*Figure: Ten seconds of saved, cleaned ECG (top) and PPG (bottom) during STRESS (75–85 s). These are not the untouched acquisition signals.*

In this excerpt the ECG has substantial fluctuations around the recognizable spikes, making some R-peak positions harder to judge by eye. The PPG looks more regular, with identifiable pulses, although their heights and shapes vary and some have smaller secondary peaks. This supports the team's observations about acquisition difficulties but **does not demonstrate that the peak detections were correct or identify the cause of the noise**. In particular, we cannot establish whether the unusually high ECG RMSSD reflects genuine beat-to-beat variability, missed/extra peaks, or measurement noise. A short excerpt also cannot represent every second of the recording.

The PPG having good accepted coverage during STRESS does not contradict the need to adjust the sensor earlier: the adjustments may have improved the signal, and automatic screening only checks the exported intervals. We have not treated the participant's appearance as an established explanatory variable.

## 6. What we can reasonably conclude

Our most consistent finding is that ECG-derived mean heart rate rose during the Stroop phase and fell during recovery. ECG RMSSD also tended to decrease during the task and increase afterward, but individual results varied and some values may be affected by noise or peak timing. PPG generally tracked the average rate more closely than it tracked ECG-derived RMSSD.

The experiment also showed a practical limitation of biomedical signal analysis: **a signal can produce a reasonable average heart rate while still giving unreliable interval-variability measurements.** This is particularly relevant to recordings 04, 06 and 11.

These are **descriptive findings**, not a statistically established stress effect or a clinical validation of PPG-derived HRV. We have not run inferential significance tests or established formal Bland–Altman agreement limits.

## 7. Limitations and points

- **Short recordings:** One minute per phase is an ultra-short-term measurement; it should not be compared directly with standard five-minute HRV reference values.
- **Fixed order:** REST always came first, STRESS second and RECOVERY last, so time/order effects cannot be separated from task-related changes.
- **Beat verification:** Reviewed-peak CSV files exist, but the metadata does not confirm full manual review or independent classification of normal sinus beats. **TODO (peak-review teammate): confirm the review process and update this statement.**
- **Missing or noisy data:** The two channels have different accepted coverage in some phases; recording 04 lacks PPG RECOVERY entirely.
- **Sensor timing:** Shared exported timestamps do not independently prove exact native device synchronization or absence of channel latency.
- **No stress scores:** We did not independently establish how stressed each participant felt during the task.

These limitations don't make the project invalid. They tell the reader how far the evidence can go.

## 8. Relevant files

| File | What it answers |
|---|---|
| [`phase_metrics_all.csv`](analysis/results/phase_metrics_all.csv) | What were the mean rate, SD and RMSSD values for each recording, channel and phase? |
| [`phase_change_summary.csv`](analysis/results/phase_change_summary.csv) | How did the metrics change between phases across recordings? |
| [`method_comparison_qc.csv`](analysis/results/method_comparison_qc.csv) | How different were ECG and PPG, and where were quality concerns flagged? |
| [`method_comparison_matched_windows.csv`](analysis/results/method_comparison_matched_windows.csv) | Do the ECG–PPG differences remain when comparing accepted overlapping periods? |
| [`recording_inventory.csv`](analysis/results/recording_inventory.csv) | Which recording exports were included, and how many intervals passed screening? |

## Background references

For the scientific context and full reference list, see the main [README](README.md), especially the papers by Shaffer and Ginsberg (2017), Munoz et al. (2015), Peltola (2012), Correia et al. (2020) and Singstad et al. (2021). The numerical claims in this file come from **our own saved analysis CSVs**, not from those publications.
