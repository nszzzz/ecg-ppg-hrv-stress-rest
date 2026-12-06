import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_loader import validate_directory
from src.validation import recording_report


class IntakeTests(unittest.TestCase):
    def test_phase_boundaries_and_missing_timestamps(self):
        time = np.delete(np.arange(182.), 65)
        frame = pd.DataFrame(dict(time_s=time, ecg_raw_mv=1., ppg_raw_v=np.where(time < 100, 1., np.nan)))
        report = recording_report(frame)
        self.assertEqual(report["gaps"], [dict(previous_s=64., next_s=66., missing_samples=1)])
        self.assertEqual(report["phases"]["REST"]["ecg"]["present"], 60)
        self.assertEqual(report["phases"]["STRESS"]["ecg"]["present"], 59)
        self.assertEqual(report["phases"]["STRESS"]["ppg"], dict(present=39, expected=60))
        self.assertEqual(report["phases"]["RECOVERY"]["ecg"]["present"], 60)
        self.assertEqual(report["phases"]["RECOVERY"]["ppg"]["present"], 0)
        self.assertIsNone(report["native_hz"]["ecg"])
        frame.time_s += 1
        self.assertFalse(recording_report(frame)["phases"])

    def test_batch_keeps_valid_results_and_raw_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            valid = root / "valid.csv"
            original = b"Temps_s;ECG_Brut_mV;Tension_Brute_PPG_V\n0;1;2\n0,001;1;2"
            valid.write_bytes(original)
            valid.with_suffix(".metadata.json").write_text('{"ecg_native_hz":250}')
            (root / "bad.csv").write_text("wrong")
            output = root / "reports" / "intake.json"
            results = validate_directory(root, output)
            self.assertEqual(json.loads(output.read_text()), results)
            self.assertEqual(results["valid"]["native_hz"]["ecg"], 250)
            self.assertEqual(results["valid"]["export_grid_hz"], 1000)
            self.assertIn("error", results["bad"])
            self.assertEqual(valid.read_bytes(), original)
            valid.with_suffix(".metadata.json").write_text('{"ppg_native_hz":-1}')
            self.assertIn("error", validate_directory(root, output)["valid"])
