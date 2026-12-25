"""Error rate and speed on the sample clips: python evaluate.py [fast|accurate]"""

import argparse
import json
import sys
import time
from pathlib import Path

from stt.engine import DEFAULT_MODEL, MODELS, Transcriber
from stt.metrics import character_errors, word_errors

SAMPLES = Path(__file__).parent / "samples"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS, nargs="?", default=DEFAULT_MODEL)
    sys.stdout.reconfigure(encoding="utf-8")
    transcriber = Transcriber(parser.parse_args().model)
    pairs, audio_seconds, started = [], 0.0, time.perf_counter()
    for clip in json.loads((SAMPLES / "reference.json").read_text(encoding="utf-8")):
        result = transcriber.transcribe(str(SAMPLES / clip["file"]))
        audio_seconds += result.duration
        pairs.append((clip["text"], result.text))
        print(f"said:  {clip['text']}\nheard: {result.text}\n", flush=True)
    elapsed = time.perf_counter() - started
    for name, measure in (("WER", word_errors), ("CER", character_errors)):
        counts = [measure(*pair) for pair in pairs]
        errors, total = (sum(column) for column in zip(*counts))
        print(f"{name}: {errors}/{total} = {errors / total:.1%}")
    print(f"Speed: {audio_seconds:.1f} s of audio in {elapsed:.1f} s")


if __name__ == "__main__":
    main()
