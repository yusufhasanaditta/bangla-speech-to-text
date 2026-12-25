"""Word and character error rate for Bangla."""

import re
import unicodedata


def clean(text: str) -> str:
    """Ignore punctuation and Unicode spelling differences, keep vowel signs."""
    text = re.sub("[\u200b-\u200d\ufeff]", "", unicodedata.normalize("NFC", text))
    return " ".join(re.sub(r"[^\u0980-\u09ffa-zA-Z0-9]+", " ", text).lower().split())


def edit_distance(left: list[str] | str, right: list[str] | str) -> int:
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        current = [i]
        for j, b in enumerate(right, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def word_errors(reference: str, result: str) -> tuple[int, int]:
    words = clean(reference).split()
    return edit_distance(words, clean(result).split()), len(words)


def character_errors(reference: str, result: str) -> tuple[int, int]:
    letters = clean(reference)
    return edit_distance(letters, clean(result)), len(letters)
