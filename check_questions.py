"""Does Prism send each question to the right topic?

    python check_questions.py       56 questions in 11 languages and Hinglish. Costs well under one rupee
"""
import json
import sys

from ask import SURE_ENOUGH, choose_topic
from voice import HERE, connect

QUESTIONS = [
    ("What am I subscribed to?", "subscriptions"),
    ("How much goes on autopay every month?", "subscriptions"),
    ("मैं हर महीने किन चीज़ों के पैसे देता हूँ?", "subscriptions"),
    ("mere kitne subscription chal rahe hain", "subscriptions"),
    ("Which subscriptions got more expensive?", "price_rises"),
    ("Did anyone raise their price?", "price_rises"),
    ("किस subscription की कीमत बढ़ी?", "price_rises"),
    ("kaunsa subscription mehnga ho gaya", "price_rises"),
    ("Which subscriptions have stopped charging me?", "stopped"),
    ("Did my gym membership actually get cancelled?", "stopped"),
    ("कौन सा subscription बंद हो गया?", "stopped"),
    ("kaunsa subscription cancel ho chuka hai", "stopped"),
    ("What did the bank charge me?", "charges"),
    ("Was I fined for a failed payment?", "charges"),
    ("बैंक ने कितना charge काटा?", "charges"),
    ("bank ne kis cheez ke paise kaate", "charges"),
    ("What is my salary?", "other"),
    ("Should I buy gold this year?", "other"),
    ("मेरे खाते में कितना balance है?", "other"),
    ("kal mausam kaisa rahega", "other"),
]

# The four suggested questions on the page, in the other nine languages
for words in json.loads((HERE / "web" / "words.json").read_text(encoding="utf-8")).values():
    QUESTIONS += zip(words["tries"], ("price_rises", "charges", "subscriptions", "stopped"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    client = connect()
    right = asked_again = 0
    for question, expected in QUESTIONS:
        topic, sure = choose_topic(question, client)
        if topic == expected and (sure >= SURE_ENOUGH or expected == "other"):
            result, right = "correct", right + 1
        elif sure < SURE_ENOUGH:
            result, asked_again = "asks again", asked_again + 1
        else:
            result = "WRONG"
        print(f"{result:<11} {question}  ->  {topic} ({sure:.0%} sure)" + ("" if topic == expected else f", should be {expected}"))
    n = len(QUESTIONS)
    print(f"\nCorrect {right} of {n}. Asked again {asked_again}. Answered the wrong question {n - right - asked_again}.")


if __name__ == "__main__":
    main()
