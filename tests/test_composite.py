import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from composite import build_filter, plate_geometry, resolve_timing  # noqa: E402
from edl import Clip, Edl  # noqa: E402


class TestResolveTiming(unittest.TestCase):
    def setUp(self):
        self.edl = Edl(clips=[Clip("a.mp4", 10, 20), Clip("a.mp4", 30, 40)])

    def test_anchor_follows_the_cut(self):
        plates = [{"file": "p.mov", "anchor": {"source": "a.mp4", "time": 32.0, "word": "nightmare"},
                   "lead": 0.5, "duration": 3.0}]
        resolved, warnings = resolve_timing(plates, self.edl)
        self.assertEqual((resolved[0]["start"], resolved[0]["end"]), (11.5, 14.5))
        self.assertEqual(warnings, [])

    def test_plate_whose_word_was_cut_is_dropped(self):
        plates = [{"file": "p.mov", "anchor": {"source": "a.mp4", "time": 25.0, "word": "gone"}, "duration": 2}]
        resolved, warnings = resolve_timing(plates, self.edl)
        self.assertEqual(resolved, [])
        self.assertIn("gone", warnings[0])

    def test_plate_end_clamped_to_timeline(self):
        plates = [{"file": "p.mov", "anchor": {"source": "a.mp4", "time": 39.0}, "duration": 5}]
        resolved, _ = resolve_timing(plates, self.edl)
        self.assertEqual(resolved[0]["end"], 20.0)

    def test_explicit_times_pass_through(self):
        resolved, _ = resolve_timing([{"file": "p.mov", "start": 1, "end": 2}], self.edl)
        self.assertEqual((resolved[0]["start"], resolved[0]["end"]), (1, 2))


class TestGeometry(unittest.TestCase):
    def test_layouts(self):
        self.assertEqual(plate_geometry({"layout": "pip", "position": "bottom-left"}, 1920, 1080),
                         ("scale=730:-2", "48", "H-h-48"))
        scale, x, _ = plate_geometry({"layout": "split-right"}, 1920, 1080)
        self.assertEqual(scale, "scale=1920/2:1080:force_original_aspect_ratio=decrease")
        self.assertEqual(x, "W/2+(W/2-w)/2")
        with self.assertRaises(ValueError):
            plate_geometry({"layout": "diagonal"}, 1920, 1080)

    def test_filter_chains_overlays(self):
        plates = [{"start": 1, "end": 2, "layout": "full"}, {"start": 3, "end": 4}]
        graph, out = build_filter(plates, 1920, 1080)
        self.assertEqual(out, "[v2]")
        self.assertIn("[0:v][p1]overlay", graph)
        self.assertIn("[v1][p2]overlay", graph)
        self.assertIn("enable='gte(t,3)*lt(t,4)'", graph)
        # Held to the end of its window, never passed through early.
        self.assertIn("eof_action=repeat", graph)
        self.assertNotIn("eof_action=pass", graph)


if __name__ == "__main__":
    unittest.main()
