"""Saaras or Dictate: which one should hear the question?

    python compare_listening.py                  English, Hindi and Tamil
    python compare_listening.py --language all   all 11 languages

Saaras writes down what it hears. Dictate writes down what the person meant, without the "um" and the false starts.
Bulbul speaks each question, both listen to the same clip, and Prism picks a topic from each text. What counts is whether
the person would get the right answer, not whether every letter matches. Dictate is tried twice: as it comes, and told to
keep only the question the person ended with ("Dictate, told"). Each question is asked in four ways:

    clean      as spoken
    hiss       with background noise at half the loudness of the voice
    loud hiss  with noise louder than the voice
    changed    the person starts one question, then asks another (English and Hindi only)

The table is saved in listening_results.md. The clips are a computer voice, so real people will be harder for both.
"""
import argparse
import array
import json
import math
import random
import sys
import tempfile
import time
import wave
from pathlib import Path

from ask import SURE_ENOUGH, choose_topic
from languages import LANGUAGES
from voice import FINAL_QUESTION, HERE, connect, dictate, listen, speak

ORDER = ("price_rises", "charges", "subscriptions", "stopped")  # of the four suggested questions on the page
CLEAN = {"en": ["Which subscriptions got more expensive?", "What did the bank charge me?", "What am I subscribed to?", "Has anything stopped charging me?"],
         "hi": ["कौन सा subscription महंगा हुआ?", "बैंक ने कितना charge लिया?", "मेरे कौन से subscription चल रहे हैं?", "कौन सा subscription बंद हो गया?"]}
CLEAN |= {code: w["tries"][:4] for code, w in json.loads((HERE / "web" / "words.json").read_text(encoding="utf-8")).items()}
CHANGED = {
    "en": ["Um, what did the bank, no sorry, which subscriptions got more expensive?", "Which subscriptions, uh, actually no, how much did the bank take in charges?",
           "Has anything stopped, wait, no, what am I, what am I subscribed to right now?", "What did the bank charge, sorry, I mean, has any subscription stopped charging me?",
           "What am I subscribed to? No, leave that. Did any of them raise the price?", "Did anything get cancelled? Actually, forget that, what fees did the bank take?",
           "Did the bank take any fees? Never mind that. Which subscriptions am I paying for?", "Which subscriptions got more expensive? No wait, which ones have stopped?"],
    "hi": ["अं, बैंक ने कितना, नहीं सॉरी, कौन सा subscription महंगा हुआ?", "कौन सा subscription, अरे नहीं, बैंक ने कितना charge काटा?",
           "क्या कुछ बंद, रुको, नहीं, मेरे कौन से subscription चल रहे हैं?", "बैंक ने कितना charge, मतलब, कौन सा subscription बंद हो गया?",
           "मेरे कौन से subscription चल रहे हैं? नहीं, वो छोड़ो। किसकी कीमत बढ़ी?", "क्या कोई subscription बंद हुआ? अच्छा रहने दो, बैंक ने कितना charge लिया?",
           "बैंक ने कितना charge लिया? वो छोड़ो। मेरे कौन से subscription चल रहे हैं?", "कौन सा subscription महंगा हुआ? नहीं रुको, कौन सा बंद हो गया?"]}


def add_hiss(source: Path, target: Path, seed: int, loudness: float = 0.5) -> Path:
    """Random noise at half the loudness of the voice."""
    with wave.open(str(source)) as w:
        params, sound = w.getparams(), array.array("h", w.readframes(w.getnframes()))
    if params.sampwidth != 2:
        raise ValueError("The clip should have 16-bit sound.")
    level = math.sqrt(sum(s * s for s in sound) / max(1, len(sound))) * loudness
    rng = random.Random(seed)
    noisy = array.array("h", (max(-32768, min(32767, int(s + rng.gauss(0, level)))) for s in sound))
    with wave.open(str(target), "wb") as w:
        w.setnchannels(params.nchannels), w.setsampwidth(2), w.setframerate(params.framerate)
        w.writeframes(noisy.tobytes())
    return target


def compare(languages: list, client, folder: Path, show=print) -> list:
    """One row per way of asking: [name, clips, {listener: right topics}, {listener: seconds}]"""
    listeners = {"Saaras": listen, "Dictate": dictate, "Dictate, told": lambda clip, c, l: dictate(clip, c, l, FINAL_QUESTION)}
    rows = {way: [way, 0, dict.fromkeys(listeners, 0), dict.fromkeys(listeners, 0.0)] for way in ("clean", "hiss", "loud hiss", "changed")}
    turn = 0
    for language in languages:
        for way, questions in (("clean", CLEAN[language]), ("hiss", CLEAN[language]), ("loud hiss", CLEAN[language]), ("changed", CHANGED.get(language, []))):
            for i, (question, topic) in enumerate(zip(questions, ORDER * 2)):
                clip = folder / f"{language}_{'changed' if way == 'changed' else 'clean'}_{i}.wav"
                if not clip.exists():
                    speak(question, clip, client, language)
                if "hiss" in way:
                    clip = add_hiss(clip, folder / f"{language}_{way.replace(' ', '_')}_{i}.wav", seed=i, loudness=1.5 if way == "loud hiss" else 0.5)
                row, turn = rows[way], turn + 1
                row[1] += 1
                for name in (list(listeners) * 2)[turn % 3:turn % 3 + 3]:  # take turns at going first
                    start = time.perf_counter()
                    text = listeners[name](clip, client, language)
                    row[3][name] += time.perf_counter() - start
                    got, sure = choose_topic(text, client, language) if text.strip() else ("nothing heard", 0)
                    right = got == topic and sure >= SURE_ENOUGH
                    row[2][name] += right
                    if not right:
                        show(f"{name} missed, {LANGUAGES[language]['name']}, {way}: said \"{question}\" heard \"{text}\" -> {got} ({sure:.0%} sure)")
    return [r for r in rows.values() if r[1]]


def table(rows: list) -> str:
    names = list(rows[0][2])
    lines = ["| Question | Clips | " + " | ".join(names) + " |", "|---|---|" + "---|" * len(names)]
    return "\n".join(lines + [f"| {way} | {n} | " + " | ".join(f"{right[x]} right, {secs[x] / n:.1f} s" for x in names) + " |" for way, n, right, secs in rows])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--language", nargs="+", choices=[*LANGUAGES, "all"], default=["en", "hi", "ta"], metavar="LANGUAGE")
    chosen = ap.parse_args().language
    chosen = list(LANGUAGES) if "all" in chosen else chosen
    with tempfile.TemporaryDirectory() as folder:
        result = table(compare(chosen, connect(), Path(folder)))
    names = ", ".join(LANGUAGES[c]["name"] for c in chosen)
    (HERE / "listening_results.md").write_text(f"# Saaras or Dictate?\n\n{time.strftime('%d %B %Y')}. {names}. See compare_listening.py for how it was measured.\n\n{result}\n", encoding="utf-8")
    print("\n" + result + "\n\nSaved in listening_results.md")


if __name__ == "__main__":
    main()
