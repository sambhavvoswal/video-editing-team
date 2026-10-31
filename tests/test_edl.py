import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from edl import Clip, Edl, load_edl, save_edl  # noqa: E402


class TestClip(unittest.TestCase):
    def test_duration(self):
        self.assertAlmostEqual(Clip(source="a.mp4", start=10.0, end=12.5).duration, 2.5)

    def test_rejects_non_positive_duration(self):
        with self.assertRaises(ValueError):
            Clip(source="a.mp4", start=10.0, end=10.0)
        with self.assertRaises(ValueError):
            Clip(source="a.mp4", start=10.0, end=5.0)


class TestEdl(unittest.TestCase):
    def setUp(self):
        self.edl = Edl(clips=[Clip("a.mp4", 10, 15), Clip("b.mp4", 0, 2), Clip("a.mp4", 30, 34)])

    def test_total_duration(self):
        self.assertAlmostEqual(self.edl.total_duration, 11.0)

    def test_to_timeline_maps_source_time(self):
        self.assertAlmostEqual(self.edl.to_timeline("a.mp4", 12), 2.0)
        self.assertAlmostEqual(self.edl.to_timeline("b.mp4", 1), 6.0)
        self.assertAlmostEqual(self.edl.to_timeline("a.mp4", 31), 8.0)

    def test_to_timeline_returns_none_for_cut_material(self):
        self.assertIsNone(self.edl.to_timeline("a.mp4", 20))
        self.assertIsNone(self.edl.to_timeline("c.mp4", 1))

    def test_retime_clips_items_to_kept_ranges(self):
        items = [{"start": 14, "end": 31, "text": "spans a cut"}, {"start": 20, "end": 25, "text": "removed"}]
        out = self.edl.retime(items, "a.mp4")
        self.assertEqual([(i["start"], i["end"]) for i in out], [(4, 5), (7, 8)])
        self.assertTrue(all(i["text"] == "spans a cut" for i in out))

    def test_padded_adds_handles_and_clamps(self):
        edl = Edl(clips=[Clip("a.mp4", 0.05, 1.0), Clip("b.mp4", 5.0, 9.9)])
        padded = edl.padded(pre=0.1, post=0.25, source_durations={"b.mp4": 10.0})
        self.assertEqual((padded.clips[0].start, padded.clips[0].end), (0.0, 1.25))
        self.assertEqual((padded.clips[1].start, padded.clips[1].end), (4.9, 10.0))

    def test_padded_merges_touching_clips_from_same_source(self):
        edl = Edl(clips=[Clip("a.mp4", 1.0, 2.0), Clip("a.mp4", 2.2, 3.0)])
        padded = edl.padded(pre=0.1, post=0.25)
        self.assertEqual(len(padded.clips), 1)
        self.assertEqual((padded.clips[0].start, padded.clips[0].end), (0.9, 3.25))

    def test_round_trip(self):
        edl = Edl(clips=[Clip("a.mp4", 1.0, 2.0, note="hi")], fps=24, width=1080, height=1920)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "edl.json"
            save_edl(edl, path)
            loaded = load_edl(path)
        self.assertEqual((loaded.fps, loaded.width, loaded.height), (24, 1080, 1920))
        self.assertEqual(loaded.clips[0].note, "hi")

    def test_loads_example_edl_with_defaults(self):
        edl = load_edl(Path(__file__).parent.parent / "config" / "example_edl.json")
        self.assertEqual(len(edl.clips), 3)
        self.assertEqual((edl.width, edl.height), (1920, 1080))


if __name__ == "__main__":
    unittest.main()
