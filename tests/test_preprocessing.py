import unittest

import numpy as np
import pandas as pd

from src.preprocessing import clean_recording


def example(seconds=20, rate=250):
    time = np.arange(seconds * rate) / rate
    return pd.DataFrame({
        "time_s": time,
        "ecg_raw_mv": np.sin(2 * np.pi * 10 * time) + 5 * np.sin(2 * np.pi * 50 * time),
        "ppg_raw_v": 2 + np.sin(2 * np.pi * 1.25 * time) + 3 * np.sin(2 * np.pi * 100 * time),
    })


class CleaningTests(unittest.TestCase):
    def test_waveforms_retain_timing_and_attenuate_interference(self):
        samples = example()
        cleaned = clean_recording(samples)
        pd.testing.assert_frame_equal(cleaned[samples.columns], samples)
        center = samples.time_s.between(4, 16)
        for column, freq in [("ecg_clean_mv", 10), ("ppg_clean_v", 1.25)]:
            expected = np.sin(2 * np.pi * freq * samples.time_s[center])
            error = cleaned.loc[center, column] - expected
            self.assertLess(np.sqrt(np.mean(error**2)), 0.02)
        self.assertEqual(cleaned.ecg_status.iloc[0], "filter_edge")
        self.assertEqual(cleaned.ecg_status.iloc[-1], "filter_edge")
        self.assertTrue(cleaned.loc[center, "ecg_status"].eq("filtered").all())

    def test_missing_channel_and_short_runs(self):
        samples = example()
        samples.loc[1000:2499, "ppg_raw_v"] = np.nan
        cleaned = clean_recording(samples)
        self.assertTrue(cleaned.ppg_status.iloc[:1000].eq("too_short").all())
        self.assertTrue(cleaned.ppg_status.iloc[1000:2500].eq("missing_input").all())
        self.assertTrue(cleaned.ppg_clean_v.iloc[:2500].isna().all())
        self.assertTrue(cleaned.ecg_clean_mv.notna().all())
        tail = clean_recording(samples.iloc[2500:])
        np.testing.assert_allclose(cleaned.ppg_clean_v.iloc[2500:], tail.ppg_clean_v, atol=1e-10)
        samples["ppg_raw_v"] = np.nan
        self.assertTrue(clean_recording(samples).ppg_status.eq("missing_input").all())

    def test_timestamp_gap_starts_independent_runs(self):
        samples = example()
        samples.loc[2500:, "time_s"] += .4
        cleaned = clean_recording(samples)
        for part in (samples.iloc[:2500], samples.iloc[2500:]):
            separate = clean_recording(part)
            np.testing.assert_allclose(cleaned.loc[part.index, "ecg_clean_mv"], separate.ecg_clean_mv)
            self.assertEqual(separate.ecg_status.iloc[0], "filter_edge")
        self.assertTrue(cleaned.ecg_status.iloc[2499:2501].eq("filter_edge").all())

    def test_unsupported_timebases(self):
        samples = example()
        samples.loc[1200, "time_s"] += .0005
        with self.assertRaisesRegex(ValueError, "Uneven"):
            clean_recording(samples)
        with self.assertRaisesRegex(ValueError, "too slow"):
            clean_recording(example(rate=50))
