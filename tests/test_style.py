import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from style_mix import _parse_source, mix  # noqa: E402
from style_probe import _caveats, _collect, _spread, dominant_crop, mode_of, profile_creator  # noqa: E402


def clip(name, *, duration=10.0, cpm=30.0, median=1.0, luma=100.0, sat=20.0,
         width=1080, height=1920, lufs=-14.1, cuts=None):
    """A per-clip record shaped like profile_clip's output, without needing ffmpeg."""
    return {
        "file": name,
        "duration_s": duration,
        "width": width,
        "height": height,
        "fps": 30.0,
        "pacing": {
            "cuts": len(cuts or []),
            "cuts_per_min": cpm,
            "avg_shot_s": median,
            "median_shot_s": median,
            "min_shot_s": 0.03,
            "first_cut_s": 0.5,
        },
        "grade": {
            "luma": {"mean": luma, "sd": 1.0},
            "saturation": {"mean": sat, "sd": 1.0},
            "contrast_range": {"mean": 200.0, "sd": 1.0},
        },
        "motion": {"mean": 10.0, "sd": 1.0},
        "loudness": {"lufs_integrated": lufs, "loudness_range_lu": 4.0},
        "cut_times": cuts or [],
    }


def profile(creator, modes):
    """A creator profile shaped like profile_creator's output."""
    return {
        "creator": creator,
        "measured": next(iter(modes.values()))["measured"],
        "modes": modes,
    }


def measured(**fields):
    return {"measured": {k: {"mean": v, "sd": 0.0} for k, v in fields.items()}}


class TestSpread(unittest.TestCase):
    def test_percentiles_and_mean(self):
        s = _spread([1.0, 2.0, 3.0, 4.0, 5.0])
        self.assertEqual((s["mean"], s["p50"], s["p10"], s["p90"]), (3.0, 3.0, 1.0, 4.0))

    def test_single_value_has_no_spread(self):
        self.assertEqual(_spread([7.0])["sd"], 0.0)

    def test_unsorted_input_is_ordered_first(self):
        self.assertEqual(_spread([5.0, 1.0, 3.0])["p50"], 3.0)


class TestCollect(unittest.TestCase):
    def test_skips_clips_missing_the_field(self):
        clips = [clip("a", luma=50.0), {"file": "b", "grade": {}}, clip("c", luma=70.0)]
        self.assertEqual(_collect(clips, "grade", "luma", "mean"), [50.0, 70.0])

    def test_missing_intermediate_key_does_not_raise(self):
        self.assertEqual(_collect([{"file": "a"}], "grade", "luma", "mean"), [])


class TestModes(unittest.TestCase):
    def test_band_edges_are_half_open(self):
        self.assertEqual(mode_of(0.0), "contemplative")
        self.assertEqual(mode_of(14.9), "contemplative")
        self.assertEqual(mode_of(15.0), "narrative")
        self.assertEqual(mode_of(59.9), "narrative")
        self.assertEqual(mode_of(60.0), "montage")
        self.assertEqual(mode_of(150.0), "strobe")
        self.assertEqual(mode_of(1000.0), "strobe")

    def test_groups_clips_and_weights_by_runtime(self):
        # Two short strobe clips and one long hold: most clips are fast, most
        # runtime is slow. The profile has to be able to say both.
        clips = [clip("hold", duration=80.0, cpm=5.0),
                 clip("fast1", duration=10.0, cpm=200.0),
                 clip("fast2", duration=10.0, cpm=180.0)]
        modes = profile_creator("x", clips)["modes"]
        self.assertEqual(set(modes), {"contemplative", "strobe"})
        self.assertEqual(modes["strobe"]["share_of_clips"], round(2 / 3, 3))
        self.assertEqual(modes["strobe"]["share_of_runtime"], 0.2)
        self.assertEqual(modes["contemplative"]["share_of_runtime"], 0.8)
        self.assertEqual(modes["strobe"]["measured"]["cuts_per_min"]["mean"], 190.0)

    def test_empty_modes_are_omitted(self):
        self.assertEqual(list(profile_creator("x", [clip("a", cpm=5.0)])["modes"]), ["contemplative"])


class TestCaveats(unittest.TestCase):
    def test_flags_platform_normalised_loudness(self):
        clips = [clip(f"c{i}", lufs=-14.1) for i in range(4)]
        self.assertTrue(any("normalisation" in n for n in _caveats(clips)))

    def test_varying_loudness_is_not_flagged(self):
        clips = [clip(f"c{i}", lufs=lufs) for i, lufs in enumerate([-9.0, -14.0, -19.0, -23.0])]
        self.assertFalse(any("normalisation" in n for n in _caveats(clips)))

    def test_flags_mixed_frame_sizes(self):
        clips = [clip("a", width=1080, height=1920), clip("b", width=1916, height=1078),
                 clip("c", width=1440, height=1080)]
        self.assertTrue(any("aspect ratio" in n for n in _caveats(clips)))

    def test_consistent_framing_is_not_flagged(self):
        clips = [clip(f"c{i}", width=1080, height=1920) for i in range(3)]
        self.assertFalse(any("aspect ratio" in n for n in _caveats(clips)))


class TestParseSource(unittest.TestCase):
    def test_weight_suffix_is_read(self):
        path, weight = _parse_source("styles/a.json:0.25")
        self.assertEqual((path.name, weight), ("a.json", 0.25))

    def test_windows_drive_letter_is_not_a_weight(self):
        path, weight = _parse_source("E:/styles/a.json")
        self.assertEqual(weight, 1.0)
        self.assertTrue(str(path).endswith("a.json"))

    def test_windows_path_with_weight(self):
        path, weight = _parse_source("E:/styles/a.json:0.7")
        self.assertEqual(weight, 0.7)
        self.assertTrue(str(path).endswith("a.json"))


class TestMix(unittest.TestCase):
    def test_weights_are_normalised(self):
        a = profile("a", {"strobe": measured(cuts_per_min=100.0)})
        b = profile("b", {"strobe": measured(cuts_per_min=200.0)})
        # 3:1 given as 75/25 of an arbitrary total, not fractions summing to 1.
        out = mix([(a, 30.0), (b, 10.0)], "strobe")
        self.assertEqual(out["target"]["cuts_per_min"]["target"], 125.0)
        self.assertEqual([m["weight"] for m in out["mix_of"]], [0.75, 0.25])

    def test_same_creator_twice_does_not_collapse(self):
        a = profile("a", {"strobe": measured(cuts_per_min=100.0)})
        out = mix([(a, 0.7), (a, 0.3)], "strobe")
        self.assertEqual(len(out["mix_of"]), 2)
        self.assertEqual(out["target"]["cuts_per_min"]["target"], 100.0)
        self.assertEqual(out["contested"], [])

    def test_disagreement_beyond_spread_is_contested(self):
        a = profile("a", {"strobe": measured(saturation_mean=10.0)})
        b = profile("b", {"strobe": measured(saturation_mean=60.0)})
        out = mix([(a, 1.0), (b, 1.0)], "strobe")
        self.assertEqual([c["field"] for c in out["contested"]], ["saturation_mean"])
        self.assertEqual(out["contested"][0]["by_creator"], {"a": 10.0, "b": 60.0})

    def test_agreement_is_not_contested(self):
        a = profile("a", {"strobe": measured(saturation_mean=20.0)})
        b = profile("b", {"strobe": measured(saturation_mean=20.0)})
        self.assertEqual(mix([(a, 1.0), (b, 1.0)], "strobe")["contested"], [])

    def test_fields_missing_from_one_creator_are_dropped(self):
        # Averaging a field only one creator has would silently report that
        # creator's own value as the blend.
        a = profile("a", {"strobe": measured(cuts_per_min=100.0, luma_mean=90.0)})
        b = profile("b", {"strobe": measured(cuts_per_min=200.0)})
        target = mix([(a, 1.0), (b, 1.0)], "strobe")["target"]
        self.assertIn("cuts_per_min", target)
        self.assertNotIn("luma_mean", target)

    def test_unknown_mode_is_rejected(self):
        a = profile("a", {"strobe": measured(cuts_per_min=100.0)})
        with self.assertRaises(SystemExit) as caught:
            mix([(a, 1.0)], "montage")
        self.assertIn("strobe", str(caught.exception))

    def test_zero_weights_are_rejected(self):
        a = profile("a", {"strobe": measured(cuts_per_min=100.0)})
        with self.assertRaises(SystemExit):
            mix([(a, 0.0)], "strobe")

    def test_mode_none_uses_whole_profile(self):
        a = profile("a", {"strobe": measured(cuts_per_min=100.0)})
        self.assertEqual(mix([(a, 1.0)], None)["target"]["cuts_per_min"]["target"], 100.0)


class TestDominantCrop(unittest.TestCase):
    def test_most_frequent_crop_wins(self):
        log = ("[Parsed_cropdetect_1] crop=1080:608:0:656\n"
               "[Parsed_cropdetect_1] crop=1080:1920:0:0\n"
               "[Parsed_cropdetect_1] crop=1080:608:0:656\n")
        self.assertEqual(dominant_crop(log), "1080:608:0:656")

    def test_no_detection_means_no_crop(self):
        self.assertIsNone(dominant_crop("nothing logged"))


if __name__ == "__main__":
    unittest.main()
