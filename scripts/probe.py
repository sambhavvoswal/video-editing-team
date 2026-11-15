"""ingest: probe raw footage with ffprobe and emit metadata.json.

Each file also gets "vfr": true/false. A variable-frame-rate source (common from
phones and screen recorders) is conformed before cutting:
    ffmpeg -i in.mp4 -fps_mode cfr -r 30 -c:a copy in_cfr.mp4
"""
from __future__ import annotations

import json
import sys

from media import is_vfr, probe


def main(paths: list[str]) -> None:
    out = {}
    for path in paths:
        info = probe(path)
        video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
        info["vfr"] = bool(video) and is_vfr(video)
        if info["vfr"]:
            print(f"warning: {path} is variable frame rate ({video['r_frame_rate']} nominal, "
                  f"{video['avg_frame_rate']} average): conform it to a constant rate before cutting", file=sys.stderr)
        out[path] = info
    json.dump(out, sys.stdout, indent=2)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: probe.py <file.mp4> [more files...]", file=sys.stderr)
        raise SystemExit(1)
    main(sys.argv[1:])
