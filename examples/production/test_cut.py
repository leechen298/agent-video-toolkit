"""Checks for the independent card exercise. No input files are modified."""
import json
import unittest
from pathlib import Path

from check_cut import inspect_cut, no_repeated_fields


def read(file):
    return json.loads(Path(__file__).with_name(file).read_text(encoding="utf-8"),
                      object_pairs_hook=no_repeated_fields)


class CutTests(unittest.TestCase):
    def setUp(self):
        self.cut = read("cut.json")

    def test_cut_and_handoff(self):
        report = inspect_cut(self.cut)
        handoff = read("handoff.json")
        self.assertEqual(handoff["edit"], report["edit"])
        self.assertEqual((report["seconds"], report["frames"], report["samples"]), ("6", 144, 288000))
        self.assertEqual([shot["render_frames"] for shot in report["shots"].values()], [78, 78])
        events = report["shots"][handoff["shot"]]["events"]
        self.assertEqual(events["touch"], {"frame": 84, "local": 12, "with_handles": 18, "sample": 168000})
        self.assertEqual([events["touch"]["frame"], events["release"]["frame"]], handoff["editable"]["range"])
        self.assertLess(events["touch"]["frame"], events["grip"]["frame"])
        self.assertLess(events["grip"]["frame"], events["release"]["frame"])

    def test_shared_boundary(self):
        hands = self.cut["shots"][1]
        hands["events"]["cut"] = 72
        self.assertEqual(inspect_cut(self.cut)["shots"]["hands"]["events"]["cut"]["local"], 0)
        self.cut["shots"][0]["events"]["cut"] = 72
        with self.assertRaises(ValueError):
            inspect_cut(self.cut)

    def test_fractional_rate_rounds_absolute_boundaries(self):
        self.cut["fps"] = [30000, 1001]
        self.cut["shots"][0]["out"] = self.cut["shots"][1]["in"] = 71
        report = inspect_cut(self.cut)
        self.assertEqual(report["samples"], 230630)
        self.assertEqual(sum(shot["samples"] for shot in report["shots"].values()), report["samples"])
        self.assertEqual(report["shots"]["hands"]["events"]["touch"]["sample"], 134534)

    def test_half_sample_rounds_up(self):
        self.cut["sample_rate"] = 44100
        self.cut["shots"][0]["events"]["start"] = 1
        self.assertEqual(inspect_cut(self.cut)["shots"]["wide"]["events"]["start"]["sample"], 1838)

    def test_bad_cuts(self):
        for key, value in [("in", 71), ("in", 73), ("out", 143), ("id", "wide"),
                           ("handles", [False, 1]), ("handles", [-1, 1]), ("events", {"touch": 144})]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                cut = read("cut.json")
                cut["shots"][1][key] = value
                inspect_cut(cut)
        with self.assertRaises(ValueError):
            inspect_cut({**self.cut, "fps": [24, 0]})
        with self.assertRaises(ValueError):
            json.loads('{"event": 1, "event": 2}', object_pairs_hook=no_repeated_fields)


if __name__ == "__main__":
    unittest.main()
