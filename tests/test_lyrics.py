import io
import sys
import wave
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import lyrics

TEXT = "Streamkaro Media went up from ₹499 to ₹519."


def in_order(times, length):
    return all(0 <= a <= b <= length for a, b in times) and all(x[0] <= y[0] for x, y in zip(times, times[1:]))


def test_clip_length():
    f = io.BytesIO()
    with wave.open(f, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000), w.writeframes(b"\0\0" * 24000)
    assert lyrics.clip_length(f.getvalue()) == 1.5


def test_the_guess_covers_the_clip_and_gives_amounts_more_time():
    times = lyrics.guess(TEXT, 5)
    assert times[0][0] == 0 and times[-1][1] == 5 and in_order(times, 5)
    assert times[5][1] - times[5][0] > 2 * (times[4][1] - times[4][0])


def test_matched_words_use_the_real_times_and_amounts_fill_the_gap():
    heard = [("Stream", .1, .4), ("karo", .4, .7), ("media", .7, 1.1), ("went", 1.2, 1.4), ("up", 1.4, 1.5), ("from", 1.5, 1.8), ("four", 1.9, 2.1),
             ("hundred", 2.1, 2.4), ("ninety", 2.4, 2.7), ("nine", 2.7, 3.0), ("to", 3.1, 3.2), ("five", 3.3, 3.5), ("nineteen", 3.5, 4.2), ("rupees.", 4.2, 4.6)]
    times = lyrics.match(TEXT, heard, 4.8)
    assert times[1] == [.7, 1.1] and times[5] == [1.8, 3.1] and times[7] == [3.2, 4.6] and times[0] == [.1, .7] and in_order(times, 4.8)


def test_hindi():
    text = "Streamkaro ₹499 से बढ़कर ₹519 हो गया।"
    heard = [("स्ट्रीमकारो", 0, .8), ("499", .8, 2), ("रुपये", 2, 2.3), ("से", 2.3, 2.5), ("बढ़कर", 2.5, 3), ("519", 3, 4), ("रुपये", 4, 4.3), ("हो", 4.3, 4.5), ("गया।", 4.5, 5)]
    times = lyrics.match(text, heard, 5)
    assert times[2] == [2.3, 2.5] and times[6] == [4.5, 5] and in_order(times, 5)


@pytest.mark.parametrize("heard", [[], [("something", 0, 1), ("else", 1, 2)], [("went", None, None)]])
def test_too_little_heard_is_not_used(heard):
    assert lyrics.match(TEXT, heard, 5) is None


def test_overlapping_times_never_run_backwards():
    heard = [("Media", 1, 3), ("went", .5, .6), ("up", 2, 9), ("from", 2.5, 2.6), ("to", 4, 4.1)]
    assert in_order(lyrics.match(TEXT, heard, 5), 5)
