"""transcript-reader: word-timed transcript from the footage's *audio*.

Two engines, same output shape (per-file segments and words, each with
source-time start/end in seconds), so the rest of the pipeline never knows
which one ran:

- local:  openai-whisper on this machine (`pip install openai-whisper`). Free,
          offline, the default when it is installed.
- openai: OpenAI's transcription API; needs OPENAI_API_KEY.

Whisper starts words early, inside the silence before them, so every word's
start is snapped to where its sound begins (see audio.snap_onsets) unless
--no-snap is given.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys

from audio import envelope, snap_onsets

API_URL = "https://api.openai.com/v1/audio/transcriptions"
_models: dict = {}


def transcribe_local(path: str, model: str = "small", language: str | None = None) -> dict:
    import whisper  # optional dependency: pip install openai-whisper

    if model not in _models:
        _models[model] = whisper.load_model(model)
    result = _models[model].transcribe(path, word_timestamps=True, language=language)
    segments = result.get("segments", [])
    return {
        "source": path,
        "text": result.get("text", "").strip(),
        "segments": [{"start": s["start"], "end": s["end"], "text": s["text"].strip()} for s in segments],
        "words": [
            {"start": w["start"], "end": w["end"], "word": w["word"].strip(),
             "probability": round(w.get("probability", 1.0), 3)}
            for s in segments for w in s.get("words", [])
        ],
    }


def transcribe_openai(path: str, model: str = "whisper-1") -> dict:
    import requests

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set (see .env.example)")

    with open(path, "rb") as fh:
        response = requests.post(
            API_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": fh},
            data={
                "model": model,
                "response_format": "verbose_json",
                "timestamp_granularities[]": ["segment", "word"],
            },
            timeout=600,
        )
    response.raise_for_status()
    body = response.json()
    return {
        "source": path,
        "text": body.get("text", ""),
        "segments": [
            {"start": s["start"], "end": s["end"], "text": s["text"].strip()}
            for s in body.get("segments", [])
        ],
        "words": [
            {"start": w["start"], "end": w["end"], "word": w["word"].strip()}
            for w in body.get("words", [])
        ],
    }


def pick_engine(requested: str) -> str:
    if requested != "auto":
        return requested
    if importlib.util.find_spec("whisper"):
        return "local"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    raise RuntimeError("no transcriber: `pip install openai-whisper` for local, or set OPENAI_API_KEY")


def transcribe_audio(path: str, engine: str = "auto", model: str | None = None,
                     language: str | None = None, snap: bool = True) -> dict:
    engine = pick_engine(engine)
    if engine == "local":
        result = transcribe_local(path, model or "small", language)
    else:
        result = transcribe_openai(path, model or "whisper-1")
    result["engine"] = engine
    if snap and result["words"]:
        result["words"] = snap_onsets(result["words"], envelope(path))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--engine", choices=["auto", "local", "openai"], default="auto")
    parser.add_argument("--model", help="whisper size for local (default small), API model for openai")
    parser.add_argument("--language", help="e.g. en; skips language detection (local only)")
    parser.add_argument("--no-snap", action="store_true", help="keep whisper's word starts as they are")
    args = parser.parse_args()
    files = [transcribe_audio(p, args.engine, args.model, args.language, not args.no_snap) for p in args.files]
    json.dump({"files": files}, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
