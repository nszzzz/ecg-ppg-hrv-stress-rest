# Automatic waveform cleaning · version 1.0

The automatic pass takes the exported raw ECG and PPG voltages as inputs. It keeps the instrument's derived channels alongside the new results for later review. The undocumented device filters, voltage calibration and native sensor rates remain open questions.

| Output | Source | Single-pass filter design |
|---|---|---|
| `ecg_clean_mv` | `ecg_raw_mv` | Butterworth bandpass, 0.5–35 Hz, design order 4. A 50 Hz notch with Q=30 is included when 50 Hz lies below the export Nyquist frequency. |
| `ppg_clean_v` | `ppg_raw_v` | Butterworth bandpass, 0.5–8 Hz, design order 2. |

The ECG band is a project setting for reviewing beat-scale activity. It attenuates baseline drift and fast interference. The notch targets the prominent 50 Hz component observed in these exports. Filtering changes waveform morphology, and severe clipping or in-band artifacts can survive. The PPG design follows the pulse-band preprocessing described by Elgendi et al. The raw PPG spectra of these files also have a strong component near 100 Hz. [Elgendi et al., 2013](https://doi.org/10.1371/journal.pone.0076585)

SciPy applies cascaded second-order sections forward and backward to each continuous signal run. This avoids a systematic filter delay in the interior. Two passes square the single-pass magnitude response, and changing the frequency content can still shift the location of a particular waveform maximum. Filtering cannot establish hardware synchronization. [Butterworth design](https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.signal.butter.html) · [Notch design](https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.signal.iirnotch.html) · [Forward-backward filtering](https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.signal.sosfiltfilt.html)

## Gaps and boundaries

The median adjacent timestamp difference provides the candidate grid step. All differences must be positive integer multiples of it within a tolerance of one millionth of a step. The mean of the single-step differences gives the final grid interval. A larger multiple splits both channels at the gap. A missing voltage splits only its own channel. A recording with an unsupported timebase stops the command and is identified in the error message.

| Per-channel status | Meaning |
|---|---|
| `filtered` | Automatic result in the interior of a continuous run. Signal quality still needs review. |
| `filter_edge` | Automatic result in the first or last two seconds of a run. The filter uses two seconds of odd-reflection padding at each end. This flag marks a review margin of one cycle at the 0.5 Hz cutoff. |
| `missing_input` | Missing source voltage. The cleaned field stays empty. |
| `too_short` | The run has no samples outside the two edge margins. Raw values are retained and the cleaned field stays empty. |

## Verification on the five intake recordings

Round-trip checks confirmed all 903,204 original rows, timestamps, numeric channel values and missing spans. The cleaned PPG in recording 04 ends at 99.589 s.

Welch spectra from the filtered interiors (8,000-sample segments at the measured 1,000 Hz export grid) showed a 56–76 dB reduction in ECG power within 0.5 Hz of 50 Hz, and about 91 dB reduction in PPG power within 0.5 Hz of 100 Hz. These are interference measurements. Recordings 01–04 still have their strongest cleaned ECG spectral peak near 16.6 Hz. Its origin is unknown. Inspect those waveforms alongside the raw and device-filtered channels before using beat times.

The automated tests use known synthetic signals to check passband timing and interference attenuation. Separate tests check channel-specific missing values, short runs, timestamp gaps and unsupported sampling grids. No beat annotations were available to validate physiological timing.
