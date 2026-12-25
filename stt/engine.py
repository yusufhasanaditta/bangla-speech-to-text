"""Bangla transcription with fine-tuned Whisper models on a normal CPU."""

from dataclasses import dataclass
from itertools import chain
from pathlib import Path
from typing import BinaryIO

import av
import numpy as np
from faster_whisper import WhisperModel

SAMPLE_RATE = 16_000
MAX_MINUTES = 30
MODELS_DIR = Path(__file__).parent.parent / "models"


@dataclass(frozen=True)
class ModelInfo:
    repo: str
    revision: str  # pinned so results stay the same
    # A model trained without timestamps drops the first words when asked for them.
    has_timestamps: bool

    @property
    def folder(self) -> Path:
        return MODELS_DIR / self.repo.split("/")[1]


MODELS = {
    "fast": ModelInfo(
        "livli/whisper-small-bn-ct2", "743d8fb790570815e3d9b8ec49ea29cf53da0198", True
    ),
    "accurate": ModelInfo(
        "SayedShaun/bengali-whisper-medium-ct2", "32da13b97a574b1265c90cced9c90b440fe4b557", False
    ),
}
DEFAULT_MODEL = "fast"


class AudioError(ValueError):
    """The audio cannot be used; the message is safe to show to the user."""


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class Transcript:
    segments: tuple[Segment, ...]
    duration: float

    @property
    def text(self) -> str:
        return " ".join(segment.text for segment in self.segments)


def decode(audio: str | BinaryIO) -> np.ndarray:
    """Decode to 16 kHz mono, stopping early so a tiny file cannot fill the RAM."""
    limit = int(MAX_MINUTES * 60 * SAMPLE_RATE)
    chunks, total = [], 0
    resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
    with av.open(audio, mode="r") as container:
        stream = container.streams.audio[0]
        for frame in chain(container.decode(stream), (None,)):
            # The final None flushes what the resampler still holds.
            for part in resampler.resample(frame):
                chunk = part.to_ndarray().reshape(-1)
                chunks.append(chunk)
                total += len(chunk)
            if total > limit:
                raise AudioError(f"Audio is longer than {MAX_MINUTES} minutes")
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32) / 32768.0


class Transcriber:
    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        info = MODELS[model]
        folder = info.folder
        if not (folder / "model.bin").exists():
            raise AudioError(f"Model not found. Run: python download_model.py {model}")
        self._model = WhisperModel(str(folder), device="cpu", compute_type="int8")
        self._has_timestamps = info.has_timestamps

    def transcribe(self, audio: str | BinaryIO) -> Transcript:
        try:
            samples = decode(audio)
        except (av.error.FFmpegError, OSError, IndexError) as error:
            raise AudioError("This file is not readable audio") from error
        duration = len(samples) / SAMPLE_RATE
        if not len(samples):
            return Transcript((), 0.0)
        found, _ = self._model.transcribe(
            samples,
            language="bn",
            beam_size=1,
            vad_filter=True,  # skip silence, where Whisper tends to invent words
            without_timestamps=not self._has_timestamps,
            condition_on_previous_text=False,  # stops one mistake repeating forever
        )
        segments = tuple(
            Segment(item.start, item.end, item.text.strip()) for item in found if item.text.strip()
        )
        return Transcript(segments, duration)
