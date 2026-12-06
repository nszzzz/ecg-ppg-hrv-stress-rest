import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.peak_pilot import detect_channel


class PeakPilotTests(unittest.TestCase):
    def test_candidate_offsets_and_review_flags_stay_in_each_run(self):
        rate = 100
        time = np.arange(3300) / rate
        time[2000:] += 1
        frame = pd.DataFrame({"time_s": time, "ppg_clean_v": np.sin(time),
                              "ppg_status": "filtered"})
        frame.loc[:99, "ppg_status"] = "filter_edge"
        frame.loc[1200:1999, "ppg_status"] = "missing_input"
        local = np.array([50, 150, 250, 450, 550, 650, 750])
        with patch("src.peak_pilot.nk.ppg_peaks", return_value=(None, {"PPG_Peaks": local})), \
                patch("src.peak_pilot.nk.ppg_quality", side_effect=lambda x, **kw: np.ones(len(x))):
            report = detect_channel(frame, "ppg", "v", rate)
        self.assertEqual(report["peaks"], [*(100 + local), *(2000 + local)])
        self.assertEqual(len(report["peaks"]), len(report["template_similarity"]))
        self.assertEqual(report["issues"], [[350, 551, "unusual interval"], [2250, 2451, "unusual interval"]])
