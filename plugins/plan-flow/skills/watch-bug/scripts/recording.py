#!/usr/bin/env python3
"""Turn a screen recording into labelled contact sheets and a list of the moments the screen changes."""
import argparse, json, math, pathlib, re, shutil, subprocess, sys, time, unicodedata

SHEET_WIDTH = 2400
GAP = 8
OVERVIEW_SHEETS = 3
ZOOM_SHEETS = 2
CHANGE_FLOOR = 0.15
CHANGE_GAP = 0.25
MAX_CHANGES = 40
SILENCE_DB = -45
TIME_LIMIT = 100  # seconds for the whole call: below the Bash tool's 120, so ffmpeg never outlives it
STARTED = time.monotonic()
# The recording is untrusted: only real video containers, so no playlist can name another file or a host.
SOURCE = ("-protocol_whitelist", "file", "-format_whitelist", "mov,matroska")


class Unreadable(Exception):
    pass


def run(*args):
    left = max(TIME_LIMIT - (time.monotonic() - STARTED), 0.1)
    try:
        return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace",
                              timeout=left)
    except subprocess.TimeoutExpired:
        raise Unreadable(f"took longer than {TIME_LIMIT} s: cut out the part that shows the bug") from None


def source(path):
    """`file:` and an absolute path keep a name like `http:x.mp4` or `-report` a plain file."""
    return f"file:{path.absolute()}"


def loose(name):
    return " ".join(unicodedata.normalize("NFC", name).split())


def find_video(raw):
    for text in (raw, re.sub(r"\\(.)", r"\1", raw)):
        path = pathlib.Path(text).expanduser()
        if path.is_file():
            return path
        if path.parent.is_dir():
            # macOS puts a narrow no-break space in recording names, and it is lost on retyping.
            same = [p for p in path.parent.iterdir() if loose(p.name) == loose(path.name)]
            if len(same) == 1 and same[0].is_file():
                return same[0]
    raise Unreadable(f"no such file: {raw}")


def probe(path):
    out = run("ffprobe", "-v", "error", "-show_entries",
              "format=duration:stream=codec_type,width,height,avg_frame_rate:stream_side_data=rotation",
              "-of", "json", *SOURCE, source(path))
    try:
        data = json.loads(out.stdout)
        streams = data["streams"]
        video = next(s for s in streams if s.get("codec_type") == "video")
        duration = float(data["format"]["duration"])
        width, height = video["width"], video["height"]
        turned = any(abs(int(d.get("rotation", 0))) % 180 == 90 for d in video.get("side_data_list", []))
        num, den = (int(n) for n in video["avg_frame_rate"].split("/"))
    except (KeyError, ValueError, StopIteration):
        raise Unreadable(f"not a video: {path}") from None
    if out.returncode or not 0 < duration < math.inf or min(width, height) <= 0:
        raise Unreadable(f"not a video: {path}")
    if turned:
        width, height = height, width
    return {"duration": round(duration, 2), "width": width, "height": height,
            "fps": round(num / den, 2) if den else 0,
            "audio": any(s.get("codec_type") == "audio" for s in streams)}


def grid(info):
    columns, rows = (7, 2) if info["height"] > info["width"] else (3, 3)
    tile = min((SHEET_WIDTH - GAP * (columns - 1)) // columns, info["width"]) // 2 * 2
    return columns, rows, tile


def sheets(path, info, out_dir, name, start, end, fps, limit):
    columns, rows, tile = grid(info)
    per_sheet = columns * rows
    wanted = fps
    fps = min(fps, (per_sheet * limit - 1) / max(end - start, 0.001))
    ticks = math.ceil(round((end - start) * fps, 6)) + 1
    # round=up: tick N shows the last frame at or before N. The padding gives the final state a tile.
    chain = (f"tpad=stop_mode=clone:stop_duration={2 / fps:.6f},fps=fps={fps:.6f}:round=up,"
             f"trim=end_frame={ticks},metadata=add:key=tile:value=1,metadata=print:key=tile:file=-,scale={tile}:-2,"
             f"tile={columns}x{rows}:padding={GAP}:color=red")
    for old in out_dir.glob(f"{name}-*.png"):
        old.unlink()
    out = run("ffmpeg", "-hide_banner", "-nostats", "-y", "-ss", str(start), "-t", str(end - start),
              *SOURCE, "-i", source(path), "-an", "-vf", chain, "-frames:v", str(limit),
              str(out_dir).replace("%", "%%") + f"/{name}-%d.png")
    # Read from stdout: stderr repeats the file's own tags, which can imitate any log line.
    shown = re.findall(r"^frame:\d+ +pts:\d+ +pts_time:(\d+(?:\.\d+)?)$", out.stdout, re.M)
    times = [round(min(start + float(t), end), 2) for t in shown]
    files = sorted(out_dir.glob(f"{name}-*.png"))
    if out.returncode or not files or not times:
        raise Unreadable(f"no frames between {start} and {end}: {out.stderr.strip()[-300:]}")
    return {"fps": round(fps, 3), "reduced": fps < wanted, "columns": columns,
            "sheets": [{"file": str(f), "times": times[i * per_sheet:(i + 1) * per_sheet]}
                       for i, f in enumerate(files)]}


def changes(path):
    out = run("ffmpeg", "-v", "error", *SOURCE, "-i", source(path), "-an", "-vf",
              "scale=320:-2,scdet=threshold=0,metadata=print:key=lavfi.scd.score:file=-", "-f", "null", "-")
    bursts = []
    for time, score in re.findall(r"pts_time:([\d.]+)\s+lavfi\.scd\.score=([\d.]+)", out.stdout):
        time, score = float(time), float(score)
        if score < CHANGE_FLOOR:
            continue
        if bursts and time - bursts[-1]["to"] <= CHANGE_GAP:
            bursts[-1]["to"] = time
            bursts[-1]["score"] = max(bursts[-1]["score"], score)
        else:
            bursts.append({"from": time, "to": time, "score": score})
    strongest = sorted(bursts, key=lambda b: -b["score"])[:MAX_CHANGES]
    return [{k: round(v, 2) for k, v in b.items()} for b in sorted(strongest, key=lambda b: b["from"])]


def sound(path, info):
    if not info["audio"]:
        return []
    out = run("ffmpeg", "-hide_banner", "-nostats", *SOURCE, "-i", source(path), "-vn", "-af",
              f"silencedetect=n={SILENCE_DB}dB:d=0.3,ametadata=print:file=-", "-f", "null", "-")
    spans, at = [], 0.0
    for kind, time in re.findall(r"^lavfi\.silence_(start|end)=(-?\d+(?:\.\d+)?)$", out.stdout, re.M):
        time = max(float(time), 0)
        if kind == "start" and time - at > 0.05:
            spans.append([round(at, 2), round(time, 2)])
        at = time if kind == "end" else math.inf
    if info["duration"] - at > 0.05:
        spans.append([round(at, 2), info["duration"]])
    return spans


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("overview", "zoom", "frame"):
        command = commands.add_parser(name)
        command.add_argument("video")
        command.add_argument("out_dir", type=lambda text: pathlib.Path(text).resolve())
        if name == "zoom":
            command.add_argument("--from", dest="start", type=float, required=True)
            command.add_argument("--to", dest="end", type=float, required=True)
            command.add_argument("--fps", type=float, default=5)
        if name == "frame":
            command.add_argument("--at", type=float, required=True)
    args = parser.parse_args(argv)

    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("ffmpeg is not installed (macOS: brew install ffmpeg)", file=sys.stderr)
        return 3
    try:
        path = find_video(args.video)
        info = probe(path)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        if args.command == "overview":
            spans = sound(path, info)
            result = {"video": {"file": str(path), **info}, "sound": spans,
                      "sound_seconds": round(sum(b - a for a, b in spans), 1), "changes": changes(path),
                      **sheets(path, info, args.out_dir, "overview", 0, info["duration"], 1, OVERVIEW_SHEETS)}
        elif args.command == "zoom":
            start, end = max(args.start, 0), min(args.end, info["duration"])
            if not (start < end and args.fps > 0):
                raise Unreadable(f"empty range: {args.start} to {args.end} in {info['duration']} s")
            name = f"zoom-{start:g}-{end:g}"
            result = sheets(path, info, args.out_dir, name, start, end, min(args.fps, info["fps"] or args.fps),
                            ZOOM_SHEETS)
        else:
            if not 0 <= args.at <= info["duration"]:
                raise Unreadable(f"{args.at} is outside the recording ({info['duration']} s)")
            at = min(args.at, max(info["duration"] - 0.2, 0))
            target = args.out_dir / f"frame-{at:g}.png"
            target.unlink(missing_ok=True)
            out = run("ffmpeg", "-v", "error", "-y", "-ss", str(at), *SOURCE, "-i", source(path), "-frames:v", "1",
                      "-update", "1", str(target))
            if out.returncode or not target.is_file():
                raise Unreadable(f"no frame at {at}: {out.stderr.strip()[-300:]}")
            result = {"file": str(target), "time": at}
    except Unreadable as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
