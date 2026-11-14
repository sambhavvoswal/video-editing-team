import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from readability import ass_colour, check_captions, contrast, parse_srt, parse_style, rgb_luminance  # noqa: E402
from ui_zones import (DEFAULT_ZONES_PATH, collisions, first_text_at, grid_size, lit_cells, load_zones,  # noqa: E402
                      rect_cells, spans, zone_hits)

HAS_FFMPEG = shutil.which("ffmpeg") is not None
if HAS_FFMPEG:
    from edl import Clip, Edl
    from media import run
    from qa import check
    from ui_zones import check_layers

GW, GH = grid_size(1080, 1920)


def frame_with(cells: set[tuple[int, int]], value: int = 255) -> bytes:
    data = bytearray(GW * GH)
    for x, y in cells:
        data[y * GW + x] = value
    return bytes(data)


def block(x0: int, y0: int, x1: int, y1: int) -> set[tuple[int, int]]:
    return {(x, y) for x in range(x0, x1) for y in range(y0, y1)}


class TestZoneFile(unittest.TestCase):
    def test_every_fail_zone_sits_inside_its_warn_zone(self):
        spec = json.loads(Path(DEFAULT_ZONES_PATH).read_text())
        for platform, sides in spec.items():
            if platform.startswith("_"):
                continue
            for side, levels in sides.items():
                (fx0, fy0, fx1, fy1), (wx0, wy0, wx1, wy1) = levels["fail"], levels["warn"]
                self.assertTrue(wx0 <= fx0 and wy0 <= fy0 and fx1 <= wx1 and fy1 <= wy1, f"{platform}.{side}")

    def test_unknown_platform_is_an_error_not_an_empty_check(self):
        with self.assertRaises(ValueError):
            load_zones(["myspace"])


class TestZoneHits(unittest.TestCase):
    def setUp(self):
        self.zones = load_zones(["instagram"])

    def test_title_in_the_top_bar_fails(self):
        hits = zone_hits(block(30, 5, 80, 15), self.zones, GW, GH, min_cells=4)
        self.assertEqual(hits["top"]["severity"], "fail")
        self.assertEqual(hits["top"]["platforms"], {"instagram"})

    def test_centred_title_is_clear(self):
        self.assertEqual(zone_hits(block(30, 80, 80, 100), self.zones, GW, GH, min_cells=4), {})

    def test_type_just_below_the_bar_only_warns(self):
        # Instagram: fail is the top 11%, warn the top 14% (rows 21-26 of 192).
        hits = zone_hits(block(30, 23, 80, 26), self.zones, GW, GH, min_cells=4)
        self.assertEqual(hits["top"]["severity"], "warn")

    def test_right_rail_is_only_the_lower_half(self):
        upper = zone_hits(block(100, 30, 106, 40), self.zones, GW, GH, min_cells=4)
        lower = zone_hits(block(100, 120, 106, 130), self.zones, GW, GH, min_cells=4)
        self.assertNotIn("right", upper)
        self.assertEqual(lower["right"]["severity"], "fail")

    def test_a_graze_below_min_cells_is_ignored(self):
        self.assertEqual(zone_hits(block(50, 10, 52, 11), self.zones, GW, GH, min_cells=4), {})

    def test_rect_cells_scale_to_the_grid(self):
        self.assertEqual(rect_cells([0, 0.8, 1, 1], GW, GH), (0, round(0.8 * GH), GW, GH))


class TestSpans(unittest.TestCase):
    def test_lit_cells_are_measured_against_the_canvas_not_black(self):
        grey = bytearray([128] * (GW * GH))
        grey[0] = 250
        self.assertEqual(lit_cells(bytes(grey), GW, GH), {(0, 0)})

    def test_consecutive_hits_merge_into_one_span_with_a_box(self):
        zones = load_zones(["instagram", "tiktok"])
        top = block(30, 2, 80, 10)
        lay = {"item": "title.mov", "kind": "plate", "start": 2.0, "cells": [set(), top, top, top, set()]}
        found, full = spans(lay, zones, 1080, 1920, min_cells=4)
        self.assertEqual(full, [])
        self.assertEqual(len(found), 1)
        span = found[0]
        self.assertEqual((span["side"], span["severity"], span["start"], span["end"]), ("top", "fail", 2.25, 3.0))
        self.assertEqual(span["platforms"], ["instagram", "tiktok"])
        self.assertEqual(span["box_px"], [300, 20, 800, 100])

    def test_a_full_frame_card_is_noted_not_failed(self):
        card = lit_cells(frame_with(block(0, 0, GW, GH)), GW, GH, base=0)
        lay = {"item": "card.mov", "kind": "plate", "start": 0.0, "cells": [card]}
        found, full = spans(lay, load_zones(["instagram"]), 1080, 1920, min_cells=4)
        self.assertEqual(found, [])
        self.assertEqual(full, [0.0])


class TestCollisionsAndHook(unittest.TestCase):
    def test_a_caption_on_a_plate_collides_only_while_both_are_up(self):
        # Captions are sampled from t=0; the plate's samples start at 1.0 s (tick 4).
        caps = {"item": "caps.srt", "cells": [set()] * 4 + [block(20, 120, 80, 130)] * 4}
        plate = {"item": "lower_third.mov", "start": 1.0, "cells": [block(10, 125, 90, 140)] * 2 + [set()] * 2}
        found = collisions(caps, [plate], 1080, 1920, min_cells=4)
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]["plate"], found[0]["start"], found[0]["end"]), ("lower_third.mov", 1.0, 1.5))

    def test_captions_over_a_background_card_are_not_a_collision(self):
        caps = {"item": "caps.srt", "cells": [block(20, 120, 80, 130)]}
        card = {"item": "card.mov", "start": 0.0, "cells": [block(0, 0, GW, GH)]}
        self.assertEqual(collisions(caps, [card], 1080, 1920, min_cells=4), [])

    def test_first_text_is_the_earliest_lit_sample_of_any_layer(self):
        late_title = {"start": 2.0, "cells": [block(1, 1, 5, 5)]}
        caps = {"start": 0.0, "cells": [set(), set(), block(1, 1, 5, 5)]}
        self.assertEqual(first_text_at([late_title, caps]), 0.5)
        self.assertIsNone(first_text_at([{"start": 0.0, "cells": [set()]}]))


class TestReadability(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.srt = Path(self.tmp.name) / "c.srt"

    def tearDown(self):
        self.tmp.cleanup()

    def captions(self, *cues):
        self.srt.write_text("\n".join(f"{n}\n00:00:0{a},000 --> 00:00:0{b},{ms}\n{text}\n"
                                      for n, (a, b, ms, text) in enumerate(cues, start=1)), encoding="utf-8")
        return str(self.srt)

    def test_style_parsing_and_colours(self):
        style = parse_style("FontSize=12.5,PrimaryColour=&H0000FFFF,BorderStyle=3")
        self.assertEqual(style["FontSize"], "12.5")
        self.assertEqual(style["Outline"], "1")                       # ffmpeg's default kept
        self.assertEqual(ass_colour(style["PrimaryColour"]), (255, 255, 0))   # BBGGRR: yellow
        self.assertAlmostEqual(contrast(rgb_luminance((255, 255, 255)), rgb_luminance((0, 0, 0))), 21.0)

    def test_srt_tags_are_stripped(self):
        cues = parse_srt(self.captions((0, 1, "000", 'say <font color="#F0186A">Alexa</font>')))
        self.assertEqual(cues, [{"start": 0.0, "end": 1.0, "lines": ["say Alexa"]}])

    def test_small_font_fails_and_a_readable_cue_passes(self):
        srt = self.captions((0, 2, "000", "hello there"))
        small = check_captions(srt, "FontSize=6,Outline=1", 1920, (GW, GH), {}, [set()] * 8, 4)
        big = check_captions(srt, "FontSize=12.5,Outline=1", 1920, (GW, GH), {}, [set()] * 8, 4)
        self.assertEqual([i["check"] for i in small["issues"]], ["font_size"])
        self.assertFalse(small["readable"])
        self.assertEqual(big["issues"], [])
        self.assertTrue(big["readable"])

    def test_three_drawn_lines_fail_even_if_the_srt_has_one(self):
        srt = self.captions((0, 2, "000", "a very long caption that libass had to wrap twice over"))
        font_rows = round(12.5 * 1920 / 288 * 1.25 / 10)                  # one line's pitch in 10 px cells
        drawn = block(10, 100, 98, 100 + 3 * font_rows)
        report = check_captions(srt, "FontSize=12.5,Outline=1", 1920, (GW, GH), {}, [drawn] * 8, 4)
        checks = {i["check"]: i for i in report["issues"]}
        self.assertEqual(checks["lines"]["value"], 3)
        self.assertNotIn("chars_per_line", checks)    # 55 chars shared across 3 drawn lines is 19 each
        self.assertFalse(report["readable"])

    def test_fast_and_brief_cues_only_warn(self):
        srt = self.captions((0, 0, "200", "much too many words here"))
        report = check_captions(srt, "FontSize=12.5,Outline=1", 1920, (GW, GH), {}, [set()] * 4, 4)
        self.assertEqual({i["check"] for i in report["issues"]}, {"reading_speed", "on_screen"})
        self.assertTrue(report["readable"])

    def test_contrast_comes_from_a_stroke_or_box_else_the_background(self):
        srt = self.captions((0, 2, "000", "hello"))
        drawn = block(40, 100, 60, 105)
        white_bg = [bytes([235]) * (GW * GH)] * 8                         # limited-range white
        thin = check_captions(srt, "FontSize=12.5,Outline=0.1", 1920, (GW, GH), {}, [drawn] * 8, 4, white_bg)
        stroke = check_captions(srt, "FontSize=12.5,Outline=1", 1920, (GW, GH), {}, [drawn] * 8, 4, white_bg)
        self.assertEqual(thin["contrast_from"], "background")
        self.assertEqual([i["check"] for i in thin["issues"]], ["contrast"])
        self.assertEqual(stroke["contrast_from"], "stroke")
        self.assertTrue(stroke["readable"])


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg not installed")
class TestOverlayLayers(unittest.TestCase):
    W, H, FPS = 360, 640, 30

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.source = cls.dir / "source.mp4"
        run(["-f", "lavfi", "-i", f"testsrc2=s={cls.W}x{cls.H}:r={cls.FPS}:d=3",
             "-f", "lavfi", "-i", "sine=f=440:r=48000:d=3", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-shortest", str(cls.source)])
        cls.edl = Edl([Clip(str(cls.source), 0, 3)], fps=cls.FPS, width=cls.W, height=cls.H)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def plate(self, name: str, y: int, alpha: bool = True) -> str:
        """A full-frame plate with one 200x40 block of type at height y."""
        path = self.dir / name
        source = f"color=c=black@0.0:s={self.W}x{self.H}:r={self.FPS}:d=2" + (",format=rgba" if alpha else "")
        codec = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"] if alpha else \
                ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
        run(["-f", "lavfi", "-i", source, "-vf", f"drawbox=x=80:y={y}:w=200:h=40:c=white:t=fill:replace=1", *codec, str(path)])
        return str(path)

    def test_a_title_in_the_top_bar_fails_and_a_centred_one_passes(self):
        plates = [{"file": self.plate("top.mov", 20), "layout": "full", "start": 0.0, "end": 1.0},
                  {"file": self.plate("mid.mov", 300), "layout": "full", "start": 1.0, "end": 2.0}]
        report = check_layers(self.edl, plates, platforms=["instagram"])
        self.assertFalse(report["clear"])
        self.assertEqual({h["item"] for h in report["hits"]}, {plates[0]["file"]})
        hit = report["hits"][0]
        self.assertEqual((hit["side"], hit["severity"]), ("top", "fail"))
        self.assertAlmostEqual(hit["start"], 0.0, delta=0.01)
        self.assertLessEqual(hit["end"], 1.05)

    def test_footage_plates_are_skipped_not_measured(self):
        report = check_layers(self.edl, [{"file": self.plate("broll.mp4", 20, alpha=False), "layout": "full",
                                          "start": 0.0, "end": 1.0}], platforms=["instagram"])
        self.assertTrue(report["clear"])
        self.assertEqual(len(report["skipped"]), 1)

    def test_captions_are_measured_with_their_burn_in_style(self):
        # force_style takes legacy SSA alignment: 1-3 bottom, 5-7 top, 9-11 middle (10 = centre).
        srt = self.dir / "caps.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:02,000\nhello there\n", encoding="utf-8")
        low = check_layers(self.edl, captions=str(srt), caption_style="FontSize=24,Alignment=2,MarginV=4",
                           platforms=["instagram"])
        mid = check_layers(self.edl, captions=str(srt), caption_style="FontSize=24,Alignment=10",
                           platforms=["instagram"])
        self.assertEqual([(h["side"], h["severity"]) for h in low["hits"]], [("bottom", "fail")])
        top = check_layers(self.edl, captions=str(srt), caption_style="FontSize=24,Alignment=6",
                           platforms=["instagram"])
        self.assertTrue(mid["clear"])
        self.assertEqual(mid["hits"], [])
        self.assertEqual([h["side"] for h in top["hits"]], ["top"])

    def test_qa_says_when_ui_zones_were_not_checked(self):
        spec = {"min_duration_seconds": 1, "max_duration_seconds": 10, "required_width": self.W,
                "required_height": self.H, "min_integrated_loudness_lufs": -40, "max_integrated_loudness_lufs": 0,
                "cut_diff_threshold": 20, "max_flash_frames": 2, "max_freeze_seconds": 0.5,
                "freeze_noise_db": -55, "max_av_drift_seconds": 0.25, "ui_platforms": ["instagram"]}
        unchecked = check(str(self.source), spec)
        self.assertNotIn("ui_zones_clear", unchecked["checks"])
        self.assertIn("not checked", unchecked["warnings"][0])
        checked = check(str(self.source), spec, {"edl": self.edl, "plates": [
            {"file": self.plate("qa_top.mov", 20), "layout": "full", "start": 0.0, "end": 1.0}]})
        self.assertFalse(checked["checks"]["ui_zones_clear"])
        self.assertFalse(checked["passed"])


if __name__ == "__main__":
    unittest.main()
