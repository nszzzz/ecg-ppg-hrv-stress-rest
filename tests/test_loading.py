import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.data_loader import load_recording, load_recordings


HEADER = "ECG_Brut_mV;Temps_s;Tension_Brute_PPG_V"


class LoadingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "recording_test.csv"

    def write(self, rows, header=HEADER):
        self.path.write_text("\n".join([header, *rows]), encoding="utf-8-sig")

    def test_automatic_discovery_and_numeric_values(self):
        self.write([";0;0,2;", "1,23;0,002;0,3;", "1,24;0,003;;78"], HEADER + ";BPM_ECG")
        other = self.path.with_name("another.CSV")
        other.write_text(HEADER + "\n3;0;2", encoding="utf-8")
        self.path.with_suffix(".json").write_text("{}", encoding="utf-8")

        recordings = load_recordings(self.path.parent)
        self.assertEqual(list(recordings), ["another", "recording_test"])
        samples = recordings["recording_test"]
        self.assertEqual(samples.index.tolist(), [0, 1, 2])
        self.assertEqual(samples.time_s.tolist(), [0, 0.002, 0.003])
        self.assertEqual(samples.loc[2, "ecg_raw_mv"], 1.24)
        self.assertTrue(pd.isna(samples.loc[0, "ecg_raw_mv"]))
        self.assertTrue(pd.isna(samples.loc[2, "ppg_raw_v"]))
        self.assertTrue(pd.isna(samples.loc[1, "ecg_bpm"]))

    def test_empty_directory(self):
        with self.assertRaisesRegex(FileNotFoundError, "No measurement CSV"):
            load_recordings(self.path.parent)

    def test_batch_identifies_invalid_recording(self):
        self.write(["1;0;invalid"])
        with self.assertRaisesRegex(ValueError, "recording_test.csv"):
            load_recordings(self.path.parent)

    def test_rejects_bad_schema_and_rows(self):
        cases = [
            (HEADER + ";Temps_s", [], "duplicate"), ("Temps_s", [], "missing columns"),
            (HEADER + ";unknown", [], "unknown columns"), (HEADER, [], "no sample rows"),
            (HEADER, ["1;0"], "fields"), (HEADER, ["1;0;2;3"], "fields"),
            (HEADER, ["1;0;bad"], "ppg_raw_v"), (HEADER, ["Inf;0;2"], "ecg_raw_mv"),
            (HEADER, ["1;NaN;2"], "time_s"), (HEADER, ["1;;2"], "elapsed times"),
            (HEADER, ["1;-1;2"], "elapsed times"), (HEADER, ["1;0;2", "1;0;2"], "elapsed times"),
            (HEADER, ["1;2;2", "1;1;2"], "elapsed times"),
        ]
        for header, rows, message in cases:
            with self.subTest(header=header, rows=rows):
                self.write(rows, header)
                with self.assertRaisesRegex(ValueError, message):
                    load_recording(self.path)
