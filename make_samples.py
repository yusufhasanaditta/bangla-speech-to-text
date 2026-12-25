"""Create synthetic Bangla test clips with the free edge-tts voices (needs internet)."""

import asyncio
import json
from pathlib import Path

import edge_tts

SAMPLES = Path(__file__).parent / "samples"


async def main() -> None:
    clips = json.loads((SAMPLES / "reference.json").read_text(encoding="utf-8"))
    await asyncio.gather(*(
        edge_tts.Communicate(clip["text"], clip["voice"]).save(str(SAMPLES / clip["file"]))
        for clip in clips
    ))
    print(f"Saved {len(clips)} clips in {SAMPLES}")


if __name__ == "__main__":
    asyncio.run(main())
