"""Exercise the public commands from a different working directory."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "scripts/direct.py"


class Commands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="shot tests ")
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.path = self.work / "分镜.json"
        self.plan = json.loads((ROOT / "assets/duel.json").read_text(encoding="utf-8"))

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, "-I", TOOL, *args], cwd=self.work,
                                capture_output=True, encoding="utf-8")
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def build(self, *args, success=True):
        self.path.write_text(json.dumps(self.plan), encoding="utf-8")
        return self.cli("build", self.path, *args, success=success)

    def test_examples(self):
        for name, count in [("duel", 4), ("teamfight", 7)]:
            with self.subTest(name=name):
                src = ROOT / f"assets/{name}.json"
                plan = json.loads(src.read_text(encoding="utf-8"))
                prompt = self.cli("build", src)
                table = self.cli("build", src, "--timeline")
                self.assertEqual(len(table.splitlines()), count + 2)
                for shot in plan["shots"]:
                    self.assertIn(shot["action"], prompt)
                    for key in ("sound", "out", "evidence"):
                        self.assertIn(shot[key], table)
                        self.assertNotIn(shot[key], prompt)

    def test_compare(self):
        archive = self.work / "prompt.txt"
        archive.write_bytes(self.build().replace("\n", "\r\n").encode("utf-8-sig"))
        self.assertIn("一致", self.build("--compare", archive))
        self.plan["shots"][0]["action"] += "变化"
        self.assertIn("不一致", self.build("--compare", archive, success=False))

    def test_invalid_times_and_feedback_fields(self):
        for key, value in (("from", 0.1), ("from", -1), ("to", 0.02),
                           ("to", 8), ("to", None), ("evidence", " "), ("out", ""),
                           ("action", 1), ("sound", [])):
            with self.subTest(key=key, value=value):
                shot = self.plan["shots"][0]
                old = shot[key]
                shot[key] = value
                self.build(success=False)
                shot[key] = old

    def test_timeline_escapes_pipes(self):
        self.plan["shots"][0]["out"] = "横移 | 继续\n遮镜"
        self.assertIn(r"横移 \| 继续 遮镜", self.build("--timeline"))

    def test_invalid_plan(self):
        for key, value in (("fps", False), ("fps", 0), ("seconds", float("inf")),
                           ("seconds", 7), ("shots", []), ("opening", "abc"),
                           ("allowed_seconds", [3, 4]), ("allowed_modes", ["first"]),
                           ("inputs", {"last": {}}), ("inputs", {"image": {}})):
            with self.subTest(key=key, value=value):
                old = self.plan.copy()
                self.plan[key] = value
                self.build(success=False)
                self.plan = old
        self.plan = []
        self.build(success=False)

    def snapshot(self):
        self.plan.update(allowed_seconds=[6], allowed_modes=["text"],
                         cost=dict(quote=12, limit=15, free_balance=20, unit="点"))

    def test_preflight_is_opt_in(self):
        self.assertIn("allowed_modes", self.build("--preflight", success=False))
        self.snapshot()
        self.assertIn("通过", self.build("--preflight"))
        self.assertNotIn("free_balance", self.build())

    def test_invalid_budget_fails_even_in_draft(self):
        for key, value in (("quote", -1), ("quote", float("nan")), ("quote", True),
                           ("limit", 11), ("free_balance", 11), ("unit", "")):
            with self.subTest(key=key, value=value):
                self.snapshot()
                self.plan["cost"][key] = value
                self.build(success=False)

    def image(self):
        data = b"P5\n2 1\n255\n\x00\xff"
        image = self.work / "锚点.pgm"
        image.write_bytes(data)
        digest = self.cli("hash", image).strip()
        self.assertEqual(digest, hashlib.sha256(data).hexdigest())
        return dict(file=image.name, type="frame", role="接点", sha256=digest)

    def test_combinations_are_explicit(self):
        self.snapshot()
        pic = self.image()
        for mode, images in [
            ("first", {"first": pic}), ("first-last", {"first": pic, "last": pic}),
            ("references", {"references": [pic]}),
            ("first+references", {"first": pic, "references": [pic]}),
            ("first-last+references", {"first": pic, "last": pic, "references": [pic]})
        ]:
            with self.subTest(mode=mode):
                self.plan.update(inputs=images, allowed_modes=["text"])
                self.build("--preflight", success=False)
                self.plan["allowed_modes"] = [mode]
                self.assertIn(mode, self.build("--preflight"))

    def test_reference_must_match(self):
        pic = self.image()
        self.plan["inputs"] = {"first": pic}
        self.build()
        (self.work / pic["file"]).write_bytes(b"changed")
        self.assertIn("校验不符", self.build(success=False))
        pic["file"] = "../outside.png"
        self.assertIn("相对路径", self.build(success=False))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg unavailable")
    def test_decoded_frame_ranges(self):
        clip = self.work / "check.mkv"
        board = self.work / "black.pgm"
        board.write_bytes(b"P5\n96 54\n255\n" + bytes(96 * 54))
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                        "color=black:s=96x54:r=10:d=1", "-f", "lavfi", "-i",
                        "color=white:s=96x54:r=10:d=1", "-filter_complex",
                        "[0:v][1:v]concat=n=2:v=1:a=0", "-c:v", "ffv1", clip], check=True)
        result = json.loads(self.cli("inspect", clip, "--board", board))
        self.assertEqual(result["frames"], 20)
        self.assertEqual(result["black"], [[0, 10]])
        self.assertEqual(result["boards"][board.name], [[0, 10]])
        self.assertEqual(result["near_static"], [[0, 10], [10, 20]])
        self.assertEqual(result["inspect_frames"], [10])


if __name__ == "__main__":
    unittest.main()
