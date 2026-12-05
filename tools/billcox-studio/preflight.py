"""Run the approved local prep stages and record a durable resumption point."""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def record(stream, step, status, **details):
    event = {"utc": datetime.now(timezone.utc).isoformat(), "step": step, "status": status, **details}
    stream.write(json.dumps(event, ensure_ascii=False) + "\n")
    stream.flush()


def run_steps(repo, vault, story, log, rss_file):
    rss_args = ["--rss-file", str(rss_file)] if rss_file else ["--rss"]
    stages = [
        ("rss", [sys.executable, str(repo / "scripts/blog_archive.py"), "--vault", str(vault), *rss_args]),
        ("studio-render", [sys.executable, str(ROOT / "pipeline.py"), "render", str(story)]),
    ]
    with log.open("a", encoding="utf-8") as stream:
        failures = []
        output_folder = None
        for name, command in stages:
            record(stream, name, "started")
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode:
                failures.append(name)
                record(stream, name, "failed", code=result.returncode, detail=result.stderr[-1800:] or result.stdout[-1800:])
                continue
            record(stream, name, "passed", detail=result.stdout.strip())
            if name == "studio-render":
                output_folder = Path(result.stdout.strip().splitlines()[-1])
        verification = "mp4-decode"
        if output_folder:
            record(stream, verification, "started")
            for file in ("vertical.mp4", "landscape.mp4"):
                result = subprocess.run(["ffmpeg", "-v", "error", "-i", str(output_folder / file),
                                         "-f", "null", "-"], capture_output=True, text=True)
                if result.returncode:
                    failures.append(verification)
                    record(stream, verification, "failed", file=file, detail=result.stderr[-1800:])
            if verification not in failures:
                record(stream, verification, "passed")
        record(stream, "preflight", "failed" if failures else "passed", retest=failures)
    return bool(failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("repo", "vault", "story", "log"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--rss-file", type=Path)
    args = parser.parse_args()
    path = args.log.resolve()
    if path.is_relative_to(args.repo.resolve()):
        parser.error("Write the private execution log outside the Git checkout")
    raise SystemExit(run_steps(args.repo, args.vault, args.story, path, args.rss_file))
