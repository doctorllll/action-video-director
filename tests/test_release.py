import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.package import FILES, NAME, ROOT, package


class SharePackage(unittest.TestCase):
    def test_rebuild_and_run_unpacked(self):
        with tempfile.TemporaryDirectory(prefix="动作 测试 ") as scratch:
            work = Path(scratch)
            first = package(work / "one")
            second = package(work / "two")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertIn(first.name, (ROOT / "README.md").read_text(encoding="utf-8"))
            with zipfile.ZipFile(first) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.namelist(), [f"{NAME}/{f}" for f in FILES])
                archive.extractall(work)
            root = work / NAME
            self.assertEqual(root.name, NAME)
            for file in root.rglob("*.md"):
                text = file.read_text(encoding="utf-8")
                for dest in re.findall(r"\]\(([^)]+)\)", text):
                    target = (file.parent / dest).resolve()
                    self.assertTrue(target.is_relative_to(root.resolve()) and target.is_file(), dest)
            run = subprocess.run([sys.executable, "-I", root / "scripts/direct.py", "build",
                                  root / "assets/duel.json"], cwd=work,
                                 capture_output=True, encoding="utf-8", check=True)
            self.assertIn("羽毛球", run.stdout)


if __name__ == "__main__":
    unittest.main()
