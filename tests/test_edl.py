import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from edl import Clip, Edl, load_edl, save_edl  # noqa: E402


class TestClip(unittest.TestCase):
    def test_duration(self):
        clip = Clip(source="a.mp4", start=10.0, end=12.5)
        self.assertAlmostEqual(clip.duration, 2.5)

    def test_rejects_non_positive_duration(self):
        with self.assertRaises(ValueError):
            Clip(source="a.mp4", start=10.0, end=10.0)
        with self.assertRaises(ValueError):
            Clip(source="a.mp4", start=10.0, end=5.0)


class TestEdl(unittest.TestCase):
    def test_total_duration(self):
        edl = Edl(clips=[
            Clip(source="a.mp4", start=0, end=5),
            Clip(source="b.mp4", start=2, end=4),
        ])
        self.assertAlmostEqual(edl.total_duration, 7.0)

    def test_round_trip(self):
        edl = Edl(clips=[Clip(source="a.mp4", start=1.0, end=2.0, note="hi")], fps=24)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "edl.json"
            save_edl(edl, path)
            loaded = load_edl(path)
        self.assertEqual(loaded.fps, 24)
        self.assertEqual(len(loaded.clips), 1)
        self.assertEqual(loaded.clips[0].note, "hi")

    def test_loads_example_edl(self):
        example = Path(__file__).parent.parent / "config" / "example_edl.json"
        edl = load_edl(example)
        self.assertEqual(len(edl.clips), 3)
        self.assertTrue(all(isinstance(c, Clip) for c in edl.clips))


if __name__ == "__main__":
    unittest.main()
