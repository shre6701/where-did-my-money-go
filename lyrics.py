"""When each word of an answer is spoken, so the page can light the words up like song lyrics.

There are two timings. The guess is instant and lets the voice start at once. The real one comes from Saaras a moment
later. Saaras writes down what it hears, so "₹499" can come back as "four hundred and ninety nine". Words that match
take their time from Saaras, and the words between them share the gap.
"""
import io
import re
import unicodedata
import wave
from difflib import SequenceMatcher


def clip_length(wav: bytes) -> float:
    """Seconds."""
    try:
        with wave.open(io.BytesIO(wav)) as w:
            rate, frame = w.getframerate(), w.getnchannels() * w.getsampwidth()
    except (wave.Error, EOFError):
        rate, frame = 22050, 2
    return max(0.1, (len(wav) - 44) / (rate * frame))  # some headers give a wrong length, so use the size


def weight(word: str) -> float:
    """Roughly how long a word takes to say. Amounts are short to write and long to say."""
    digits = sum(c.isdigit() for c in word)
    pause = 5 if word[-1] in ".।?" else 3 if word[-1] in ",:" else 0
    return (digits * 6 + 4 if "₹" in word else digits * 4 + len(word) + 1) + pause


def spread(words: list, start: float, end: float) -> list:
    """Share the time between start and end by weight."""
    total, at, out = sum(map(weight, words)), start, []
    for w in words:
        after = at + (end - start) * weight(w) / total
        out.append([at, after])
        at = after
    return out


def guess(text: str, length: float) -> list:
    return [[round(a, 3), round(b, 3)] for a, b in spread(text.split(), 0, length)]


def _plain(word: str) -> str:
    return re.sub(r"[^\w\u0900-\u0d7f]", "", unicodedata.normalize("NFC", word).lower())


def match(text: str, heard: list, length: float):
    """heard: [(word, start, end)]. Returns the times, or None if too little matched to trust it."""
    words, heard = text.split(), [h for h in heard if h[1] is not None and h[2] is not None and _plain(h[0])]
    if not words or not heard:
        return None
    times = [None] * len(words)
    for block in SequenceMatcher(None, [_plain(w) for w in words], [_plain(h[0]) for h in heard], autojunk=False).get_matching_blocks():
        for k in range(block.size):
            times[block.a + k] = [heard[block.b + k][1], heard[block.b + k][2]]
    if sum(t is not None for t in times) < len(words) * 0.3:
        return None
    i = 0
    while i < len(words):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(words) and times[j] is None:
            j += 1
        start = times[i - 1][1] if i else min(heard[0][1], length)
        end = times[j][0] if j < len(words) else max(start, min(heard[-1][2], length))
        times[i:j] = spread(words[i:j], start, max(start, end))
        i = j
    at = 0.0
    for t in times:  # never run backwards, even if two times overlap
        t[0] = min(max(t[0], at), length)
        t[1] = min(max(t[1], t[0]), length)
        at = t[0]
    return [[round(a, 3), round(b, 3)] for a, b in times]
