"""ingest: probe raw footage with ffprobe and emit metadata.json."""
from __future__ import annotations

import json
import subprocess
import sys


def probe_file(path: str) -> dict:
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", "-show_streams", path,
        ],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def main(paths: list[str]) -> None:
    metadata = {path: probe_file(path) for path in paths}
    json.dump(metadata, sys.stdout, indent=2)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: probe.py <file.mp4> [more files...]", file=sys.stderr)
        raise SystemExit(1)
    main(sys.argv[1:])
