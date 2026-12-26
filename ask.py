"""Ask a question about a statement and hear the answer.

    python ask.py data/practice/statement_01.pdf "Which subscriptions got more expensive?"
    python ask.py data/practice/statement_01.pdf "बैंक ने कितना charge लिया?" --language hi
    python ask.py data/practice/statement_01.pdf --audio question.wav        a spoken question, under 30 seconds

Languages: en hi bn gu kn ml mr od pa ta te

Sarvam Prism picks which of six topics the question is about. It writes no text and only sees the question, never
the statement. The answer itself comes from money.py.
"""
import argparse
import sys

from answers import answer
from phrases import PHRASES
from read_statement import read_statement
from translate import to_english
from voice import AUDIO, connect, listen, speak

TOPICS = {
    "subscriptions": "Which subscriptions or repeating payments the person has, or what they cost each month",
    "price_rises": "Which subscriptions got more expensive, have a higher price now, or changed price",
    "stopped": "Which subscriptions have stopped, ended or were cancelled",
    "charges": "Bank charges, fees or penalties, such as for a failed autopay or a low balance",
    "owed": "Money the bank owes the person, or has to give, pay or return to them, such as compensation or a claim for a failed payment that came back late",
    "other": "Anything else, such as salary, balance, shopping, advice or small talk",
}
SURE_ENOUGH = 0.6  # below this, ask again instead of answering the wrong question


def in_english(question: str, client, language: str) -> str:
    """Prism confused topics in Tamil, Kannada and Malayalam, so questions in other languages are translated first.
    Hindi and Hinglish worked without it."""
    if language in ("en", "hi") or question.isascii():
        return question
    try:
        return to_english(question, language, client)[0] or question
    except Exception:  # Prism can still try the original
        return question


def choose_topic(question: str, client, language: str = "en") -> tuple:
    """(topic, probability)"""
    question = in_english(question, client, language)
    reply = client.decisions.create(model="sarvam-prism", state=question, questions={
        "topic": {"type": "choice", "instructions": "What does this person want to know about their bank statement?", "criteria": TOPICS}})
    found = reply.answers["topic"]
    return found.choice, found.probabilities[found.choice]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("statement")
    ap.add_argument("question", nargs="?")
    ap.add_argument("--audio", help="a recording of the question")
    ap.add_argument("--language", choices=PHRASES, default="en")
    args = ap.parse_args()
    if bool(args.question) == bool(args.audio):
        ap.error("give either a question or --audio")
    client = connect()
    question = args.question or listen(args.audio, client, args.language)
    topic, sure = choose_topic(question, client, args.language)
    print(f"Question: {question}\nTopic:    {topic} ({sure:.0%} sure)")
    text = answer(topic if sure >= SURE_ENOUGH else "other", read_statement(args.statement, client)["transactions"], args.language)
    print(f"Answer:   {text}\nSaved     {speak(text, AUDIO / 'answer.wav', client, args.language)}")


if __name__ == "__main__":
    main()
