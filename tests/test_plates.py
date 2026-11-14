import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import plates  # noqa: E402

HAS_FFMPEG = shutil.which("ffmpeg") is not None
# Rendering through HyperFrames launches headless Chrome (~30 s); opt in with RUN_HYPERFRAMES=1.
RUN_HF = os.environ.get("RUN_HYPERFRAMES") == "1" and shutil.which("npx") is not None


def make_plate(path: Path, *, alpha: bool = True, clear: bool = True, seconds: float = 2.0, fps: int = 30) -> None:
    """Write a small test plate: a white box on a transparent (or opaque) background."""
    bg = "black@0.0" if clear else "red"
    src = f"color=c={bg}:s=320x180:r={fps}:d={seconds},format=rgba"
    box = "color=c=white:s=80x60,format=rgba[b];[0:v][b]overlay=20:20:shortest=1"
    if alpha:
        codec = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]
    else:
        codec = ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src, "-filter_complex", box,
                    *codec, str(path)], check=True)


class TestRenderCommand(unittest.TestCase):
    def test_renders_transparent_mov_at_the_cut_fps(self):
        with mock.patch.object(plates.shutil, "which", return_value="C:/node/npx.cmd"):
            cmd = plates.render_command({"source": "plates/src/hook", "file": "plates/hook.mov"}, 29.97)
        self.assertEqual(cmd[0], "C:/node/npx.cmd")
        self.assertEqual(cmd[cmd.index("--format") + 1], "mov")
        self.assertEqual(cmd[cmd.index("--fps") + 1], "29.97")
        self.assertEqual(cmd[cmd.index("-o") + 1], "plates/hook.mov")
        self.assertNotIn("-c", cmd)

    def test_composition_file_is_passed(self):
        with mock.patch.object(plates.shutil, "which", return_value="npx"):
            cmd = plates.render_command({"source": "s", "file": "f.mov", "composition": "compositions/a.html"}, 30)
        self.assertEqual(cmd[cmd.index("-c") + 1], "compositions/a.html")

    def test_missing_node_is_a_clear_error(self):
        with mock.patch.object(plates.shutil, "which", return_value=None):
            with self.assertRaises(SystemExit):
                plates.render_command({"source": "s", "file": "f.mov"}, 30)


class TestLintAndRender(unittest.TestCase):
    def fake_run(self, stdout="", returncode=0):
        return mock.patch.object(plates.subprocess, "run",
                                 return_value=subprocess.CompletedProcess([], returncode, stdout=stdout))

    def test_only_lint_errors_are_reported(self):
        out = ('{"findings": [{"severity": "error", "code": "font_family_without_font_face", "message": "impact"},'
               '{"severity": "warning", "code": "nested_structure_needs_subcomposition", "message": "x"}]}')
        with mock.patch.object(plates.shutil, "which", return_value="npx"), self.fake_run(out):
            errors = plates.lint_errors({"source": "plates/src/hook"})
        self.assertEqual(len(errors), 1)
        self.assertIn("font_family_without_font_face", errors[0])

    def test_unreadable_lint_output_is_flagged_not_ignored(self):
        with mock.patch.object(plates.shutil, "which", return_value="npx"), self.fake_run("not json"):
            self.assertIn("unreadable", plates.lint_errors({"source": "s"})[0])

    def test_failed_render_stops_with_the_log_tail(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            plate = {"source": "s", "file": str(tmp / "p.mov")}
            with mock.patch.object(plates.shutil, "which", return_value="npx"), self.fake_run(returncode=1):
                with self.assertRaises(SystemExit) as ctx:
                    plates.render(plate, 30)
            self.assertIn("p.render.log", str(ctx.exception))
        finally:
            shutil.rmtree(tmp)


class TestStale(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = self.tmp / "src"
        (self.src / ".hyperframes").mkdir(parents=True)
        (self.src / "index.html").write_text("<html></html>")
        self.plate = {"source": str(self.src), "file": str(self.tmp / "p.mov")}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def touch_later(self, path: Path):
        path.write_text(path.read_text() if path.exists() else "x")
        later = time.time() + 5
        os.utime(path, (later, later))

    def test_missing_output_is_stale(self):
        self.assertTrue(plates.is_stale(self.plate))

    def test_output_newer_than_project_is_fresh(self):
        self.touch_later(Path(self.plate["file"]))
        self.assertFalse(plates.is_stale(self.plate))

    def test_edited_project_is_stale(self):
        Path(self.plate["file"]).write_text("old")
        self.touch_later(self.src / "index.html")
        self.assertTrue(plates.is_stale(self.plate))

    def test_hyperframes_history_does_not_count_as_an_edit(self):
        Path(self.plate["file"]).write_text("old")
        self.touch_later(self.src / ".hyperframes" / "history.json")
        self.assertFalse(plates.is_stale(self.plate))


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg not installed")
class TestCheckPlate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_transparent_plate_passes(self):
        path = self.tmp / "ok.mov"
        make_plate(path)
        self.assertEqual(plates.check_plate({"file": str(path), "duration": 2.0}, 30), [])

    def test_plate_without_alpha_fails(self):
        path = self.tmp / "flat.mp4"
        make_plate(path, alpha=False)
        problems = plates.check_plate({"file": str(path)}, 30)
        self.assertIn("no alpha channel", problems[0])

    def test_alpha_channel_that_is_fully_opaque_fails(self):
        # The HyperFrames trap: the template's body background is #000, so the
        # .mov has an alpha channel but every pixel of it is solid.
        path = self.tmp / "solid.mov"
        make_plate(path, clear=False)
        problems = plates.check_plate({"file": str(path)}, 30)
        self.assertIn("transparent", problems[0])

    def test_opaque_flag_allows_a_full_screen_card(self):
        path = self.tmp / "card.mov"
        make_plate(path, clear=False)
        self.assertEqual(plates.check_plate({"file": str(path), "opaque": True}, 30), [])

    def test_plate_shorter_than_its_slot_fails(self):
        path = self.tmp / "short.mov"
        make_plate(path, seconds=1.0)
        problems = plates.check_plate({"file": str(path), "duration": 3.5}, 30)
        self.assertIn("slot is 3.50s", problems[0])

    def test_wrong_frame_rate_fails(self):
        path = self.tmp / "p25.mov"
        make_plate(path, fps=25)
        problems = plates.check_plate({"file": str(path)}, 30)
        self.assertIn("25 fps", problems[0])

    def test_missing_file(self):
        self.assertIn("missing", plates.check_plate({"file": str(self.tmp / "nope.mov")}, 30)[0])

    def test_tile_filter_lays_stills_side_by_side(self):
        stills = []
        for k in range(3):
            png = self.tmp / f"s{k}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "color=c=white@0.5:s=540x960,format=rgba", "-frames:v", "1", str(png)], check=True)
            stills.append(png)
        for n, width in ((1, 270), (3, 810)):
            out = self.tmp / f"row{n}.png"
            plates.run([a for p in stills[:n] for a in ("-i", str(p))] +
                       ["-filter_complex", plates.tile_filter(n), "-map", "[row]", "-frames:v", "1", str(out)])
            stream = plates.probe(str(out))["streams"][0]
            self.assertEqual((stream["width"], stream["height"]), (width, 480))


@unittest.skipUnless(RUN_HF and HAS_FFMPEG, "set RUN_HYPERFRAMES=1 to render through HyperFrames")
class TestHyperFramesRender(unittest.TestCase):
    PAGE = """<!doctype html><html><head><meta charset="UTF-8" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>html,body{{margin:0;width:640px;height:360px;background:{bg};}}
#t{{position:absolute;left:40px;top:120px;font:bold 80px sans-serif;color:#fff;}}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="640" data-height="360">
<div id="t" class="clip" data-start="0" data-duration="1" data-track-index="0">PLATE</div></div>
<script>const tl=gsap.timeline({{paused:true}});tl.fromTo("#t",{{opacity:0}},{{opacity:1,duration:0.3}},0);
window.__timelines["main"]=tl;tl.seek(0);</script></body></html>"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def render(self, name: str, bg: str, extra_css: str = "") -> list[str]:
        src = self.tmp / name
        src.mkdir()
        (src / "index.html").write_text(self.PAGE.format(bg=bg).replace("</style>", extra_css + "</style>"))
        plate = {"source": str(src), "file": str(self.tmp / f"{name}.mov"), "duration": 1.0}
        subprocess.run(plates.render_command(plate, 30), check=True, capture_output=True)
        return plates.check_plate(plate, 30)

    def test_transparent_page_renders_a_usable_plate(self):
        self.assertEqual(self.render("clear", "transparent"), [])

    def test_body_background_is_dropped_by_hyperframes(self):
        # The `init` template paints body #000; HyperFrames clears it for alpha formats.
        self.assertEqual(self.render("body", "#000"), [])

    def test_filled_root_is_caught(self):
        problems = self.render("root", "transparent", "#root{background:#123;}")
        self.assertIn("transparent", problems[0])
