"""Build a deterministic, single-folder skill archive from an explicit file list."""
import hashlib
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "action-video-director"
FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "assets/duel.json",
    "assets/teamfight.json",
    "references/action.md",
    "references/one-minute.md",
    "references/plan.md",
    "scripts/direct.py",
)


def package(directory):
    front = (ROOT / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
    if f"name: {NAME}" not in front.splitlines():
        raise ValueError("Skill 名称与目录不符")
    version, = re.findall(r'^  version: "(\d+\.\d+\.\d+)"$', front, re.M)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{NAME}-v{version}.zip"
    files = {}
    for file in FILES:
        source = ROOT / file
        if not source.is_file() or source.resolve() != source:
            raise ValueError(f"缺少文件或引用了链接 {file}")
        files[file] = source.read_text(encoding="utf-8").encode("utf-8")
    with zipfile.ZipFile(path, "w") as archive:
        for file, data in files.items():
            info = zipfile.ZipInfo(f"{NAME}/{file}", (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return path


if __name__ == "__main__":
    output = package(ROOT / "dist")
    print(output.name, hashlib.sha256(output.read_bytes()).hexdigest())
