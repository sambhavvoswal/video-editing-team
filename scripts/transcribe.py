"""ingest: transcribe footage audio via OpenAI's transcription API.

External connector boundary: swap transcribe_audio() for another provider
(local whisper.cpp, AWS Transcribe, etc.) and the rest of the pipeline is
unaffected as long as it returns the same {"segments": [...]} shape.
"""
from __future__ import annotations

import json
import os
import sys

import requests

API_URL = "https://api.openai.com/v1/audio/transcriptions"


def transcribe_audio(path: str, model: str = "whisper-1") -> dict:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set (see .env.example)")

    with open(path, "rb") as fh:
        response = requests.post(
            API_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": fh},
            data={"model": model, "response_format": "verbose_json"},
            timeout=300,
        )
    response.raise_for_status()
    body = response.json()
    return {
        "source": path,
        "text": body.get("text", ""),
        "segments": [
            {"start": seg["start"], "end": seg["end"], "text": seg["text"].strip()}
            for seg in body.get("segments", [])
        ],
    }


def main(paths: list[str]) -> None:
    transcripts = [transcribe_audio(path) for path in paths]
    json.dump({"files": transcripts}, sys.stdout, indent=2)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: transcribe.py <file.mp4> [more files...]", file=sys.stderr)
        raise SystemExit(1)
    main(sys.argv[1:])
