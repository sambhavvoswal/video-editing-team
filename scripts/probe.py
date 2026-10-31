"""ingest: probe raw footage with ffprobe and emit metadata.json."""
from __future__ import annotations

import json
import sys

from media import probe


def main(paths: list[str]) -> None:
    json.dump({path: probe(path) for path in paths}, sys.stdout, indent=2)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: probe.py <file.mp4> [more files...]", file=sys.stderr)
        raise SystemExit(1)
    main(sys.argv[1:])
