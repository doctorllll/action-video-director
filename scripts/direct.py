"""Offline shot planner. No network client, model SDK or account is required."""
import argparse
import hashlib
import json
import math
import shutil
import subprocess as sp
import sys
from fractions import Fraction
from pathlib import Path

MODES = {"text", "first", "first-last", "references",
         "first+references", "first-last+references"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def nonempty(x):
    return isinstance(x, str) and bool(x.strip())


def numeric(x):
    return type(x) in (int, float) and math.isfinite(x)


def number(x):
    return str(int(x)) if x == int(x) else str(x)


def digest(path):
    require(path.is_file(), f"找不到本地文件 {path.name}")
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_inputs(root, inputs):
    require(isinstance(inputs, dict) and set(inputs) <= {"first", "last", "references"},
            "inputs 只能填写 first、last、references")
    require("last" not in inputs or "first" in inputs, "尾帧缺首帧")
    refs = inputs.get("references", [])
    require(isinstance(refs, list), "references 须为数组")
    slots = [(k, inputs[k]) for k in ("first", "last") if k in inputs]
    slots += [(f"references[{i}]", ref) for i, ref in enumerate(refs)]
    for slot, image in slots:
        require(isinstance(image, dict), f"{slot} 须为对象")
        require(image.get("type") in ("board", "frame"), f"{slot} 须标明 board 或 frame")
        require(nonempty(image.get("role")), f"{slot} 缺图像用途")
        require(nonempty(image.get("file")), f"{slot} 缺文件名")
        name = Path(image["file"])
        path = (root / name).resolve()
        require(not name.is_absolute() and path.is_relative_to(root),
                f"{slot} 仅允许制作单目录及其子目录内的相对路径")
        require(nonempty(image.get("sha256")) and digest(path) == image["sha256"].lower(),
                f"{slot} 图片校验不符")
    mode = "first-last" if "last" in inputs else "first" if "first" in inputs else "text"
    if refs:
        return "references" if mode == "text" else mode + "+references"
    return mode


def check_limits(plan, mode, preflight):
    seconds = plan.get("allowed_seconds")
    modes = plan.get("allowed_modes")
    cost = plan.get("cost")
    if seconds is not None:
        require(isinstance(seconds, list) and seconds and
                all(numeric(s) and s > 0 for s in seconds), "检查 allowed_seconds")
        require(plan["seconds"] in seconds, "计划时长不在所填渠道的可用档位内")
    if modes is not None:
        require(isinstance(modes, list) and modes and
                all(isinstance(m, str) and m in MODES for m in modes), "检查 allowed_modes")
        require(mode in modes, f"输入组合 {mode} 不在所填渠道的可用模式中")
    if cost is not None:
        require(isinstance(cost, dict) and nonempty(cost.get("unit")), "缺少计价单位 unit")
        for key in ("quote", "limit", "free_balance"):
            require(numeric(cost.get(key)) and cost[key] >= 0, f"检查 cost.{key}")
        require(cost["quote"] <= cost["limit"], "报价超出本次预算")
        require(cost["quote"] <= cost["free_balance"], "可用余额不足")
    if preflight:
        missing = [k for k in ("allowed_seconds", "allowed_modes", "cost")
                   if plan.get(k) is None]
        require(not missing, "缺少离线预检数据 " + ", ".join(missing))


def parse(file, preflight=False):
    plan = json.loads(file.read_text(encoding="utf-8-sig"))
    require(isinstance(plan, dict), "制作单须为 JSON 对象")
    fps, seconds = plan.get("fps"), plan.get("seconds")
    require(numeric(fps) and fps > 0 and numeric(seconds) and seconds > 0,
            "帧率与时长须为正数")
    mode = check_inputs(file.resolve().parent, plan.get("inputs", {}))
    check_limits(plan, mode, preflight)
    for field in ("opening", "closing"):
        lines = plan.get(field)
        require(isinstance(lines, list) and all(nonempty(line) for line in lines),
                f"{field} 须为文本数组")
    shots = plan.get("shots")
    require(isinstance(shots, list) and shots, "shots 须包含至少一段")
    end = 0
    for i, row in enumerate(shots, 1):
        require(isinstance(row, dict), f"第 {i} 段须为对象")
        a, b = row.get("from"), row.get("to")
        require(numeric(a) and numeric(b) and a == end and a < b <= seconds,
                f"第 {i} 段时间有断开、重叠或越界")
        require((b - a) * fps >= 1 - 1e-9, f"第 {i} 段不足一帧")
        for key in ("action", "evidence", "out"):
            require(nonempty(row.get(key)), f"第 {i} 段缺少 {key}")
        if "sound" in row:
            require(nonempty(row["sound"]), f"第 {i} 段音效说明为空")
        end = b
    require(end == seconds, "最后一段没有覆盖到总时长")
    return plan, mode


def span(row):
    return f"{number(row['from'])}–{number(row['to'])}秒"


def build(plan):
    body = [span(row) + " " + row["action"] for row in plan["shots"]]
    return "\n".join(plan["opening"] + body + plan["closing"]) + "\n"


def timeline(plan):
    def escape(text):
        return " ".join(text.splitlines()).replace("|", r"\|")

    table = ["| 时间 | 动作与运镜 | 声音 | 验收依据 | 出点 |", "|---|---|---|---|---|"]
    for row in plan["shots"]:
        cells = [span(row), row["action"], row.get("sound", "—"), row["evidence"], row["out"]]
        table.append("| " + " | ".join(map(escape, cells)) + " |")
    return "\n".join(table) + "\n"


# A small grayscale thumbnail keeps inspection independent of NumPy.
PIXELS = 96 * 54


def source(path):
    require(path.is_file(), f"找不到本地媒体 {path.name}")
    return ["-protocol_whitelist", "file,pipe", "-i", str(path.resolve())]


def frames(path, still=False):
    args = ["ffmpeg", "-nostdin", "-v", "error", *source(path), "-map", "0:v:0",
            "-an", "-vf", "scale=96:54:flags=area,format=gray"]
    if still:
        args += ["-frames:v", "1"]
    args += ["-fps_mode", "passthrough", "-f", "rawvideo", "pipe:1"]
    with sp.Popen(args, stdout=sp.PIPE) as proc:
        try:
            while data := proc.stdout.read(PIXELS):
                require(len(data) == PIXELS, "视频帧解码不完整")
                yield data
            require(proc.wait() == 0, f"解码失败 {path.name}")
        finally:
            if proc.poll() is None:
                proc.kill()


def ranges(indices):
    result = []
    for ix in indices:
        if result and result[-1][1] == ix:
            result[-1][1] = ix + 1
        else:
            result.append([ix, ix + 1])
    return result


def difference(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / PIXELS


def inspect(movie, boards):
    require(shutil.which("ffmpeg") and shutil.which("ffprobe"), "检查视频需要 ffmpeg 和 ffprobe")
    info = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height,avg_frame_rate,duration",
                            "-of", "json", *source(movie)])
    streams = json.loads(info).get("streams")
    require(streams, "找不到视频轨")
    video = streams[0]
    rate = video.get("avg_frame_rate")
    require(rate and rate not in ("0/0", "N/A"), "无法确定平均帧率")
    fps = float(Fraction(rate))
    require(fps > 0, "平均帧率须为正数")
    refs = {}
    for path in boards:
        require(path.name not in refs, "参考板文件名重复，请分别命名")
        thumb = list(frames(path, still=True))
        require(thumb, f"无法读取拼板 {path.name}")
        refs[path.name] = thumb[0]
    matches = {name: [] for name in refs}
    dark, steady, changes = [], [], []
    previous = None
    count = 0
    for i, current in enumerate(frames(movie)):
        count += 1
        for name, ref in refs.items():
            if difference(current, ref) < 15:
                matches[name].append(i)
        if sum(current) < 8 * PIXELS:
            dark.append(i)
        if previous is not None:
            delta = difference(previous, current)
            if delta < 0.75:
                steady.append(i)
            if delta >= 30:
                changes.append((delta, i))
        previous = current
    require(count, "未解码出任何画面")
    # A quiet transition at i covers frame i-1 and frame i.
    static = [[lo - 1, hi] for lo, hi in ranges(steady) if hi - lo + 1 >= fps * 0.42]
    chosen, nearby = [], set()
    for _, i in sorted(changes, reverse=True):
        if i not in nearby:
            chosen.append(i)
            nearby.update(range(i - 3, i + 4))
    seconds = video.get("duration")
    actual = seconds not in (None, "N/A")
    return {
        "width": video["width"], "height": video["height"], "frames": count,
        "fps": fps, "seconds": round(float(seconds) if actual else count / fps, 4),
        "duration_source": "stream" if actual else "frames/avg_fps",
        "boards": {name: ranges(ix) for name, ix in matches.items()},
        "black": ranges(dark), "near_static": static, "inspect_frames": sorted(chosen)
    }


def main():
    cli = argparse.ArgumentParser(description="本地编排分镜、校验制作单、抽查视频。不会提交生成。")
    commands = cli.add_subparsers(required=True, dest="command")
    build_cmd = commands.add_parser("build", help="默认输出提示词")
    build_cmd.add_argument("plan", type=Path)
    output = build_cmd.add_mutually_exclusive_group()
    output.add_argument("--timeline", action="store_true", help="输出 Markdown 导演表")
    output.add_argument("--compare", type=Path, help="与归档提示词对照")
    output.add_argument("--preflight", action="store_true", help="要求时长、输入组合与报价快照齐全")
    verify_cmd = commands.add_parser("hash", help="计算本地参考图的 SHA-256")
    verify_cmd.add_argument("image", type=Path)
    inspect_cmd = commands.add_parser("inspect", help="输出视频的抽查帧号和可疑区间")
    inspect_cmd.add_argument("movie", type=Path)
    inspect_cmd.add_argument("--board", action="append", type=Path, default=[])
    args = cli.parse_args()
    if args.command == "hash":
        print(digest(args.image))
    elif args.command == "inspect":
        print(json.dumps(inspect(args.movie, args.board), ensure_ascii=False, indent=2))
    else:
        plan, mode = parse(args.plan, args.preflight)
        summary = f"{len(plan['shots'])} 段，{number(plan['seconds'])} 秒，{mode}"
        if args.preflight:
            print(f"所填快照通过离线预检，{summary}。尚未联网核实或提交。")
        elif args.compare:
            archived = args.compare.read_text(encoding="utf-8-sig")
            require(build(plan).rstrip("\n") == archived.rstrip("\n"), "提示词与归档不一致")
            print(f"提示词一致，{summary}")
        else:
            sys.stdout.write(timeline(plan) if args.timeline else build(plan))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ArithmeticError, sp.CalledProcessError) as exc:
        sys.exit(f"检查失败，{exc}")
