"""Subtitle formatting."""

from .engine import Segment


def srt_time(seconds: float) -> str:
    total = round(seconds * 1000)
    hours, total = divmod(total, 3_600_000)
    minutes, total = divmod(total, 60_000)
    whole, millis = divmod(total, 1000)
    return f"{hours:02}:{minutes:02}:{whole:02},{millis:03}"


def to_srt(segments: tuple[Segment, ...]) -> str:
    return "\n".join(
        f"{number}\n{srt_time(item.start)} --> {srt_time(item.end)}\n{item.text}\n"
        for number, item in enumerate(segments, 1)
    )
