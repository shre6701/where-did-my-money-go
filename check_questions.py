"""Does each question reach the right topic?

    python check_questions.py       56 questions in 11 languages and Hinglish. Costs well under one rupee
"""
import json
import sys

from ask import SURE_ENOUGH, choose_topic
from voice import HERE, connect

QUESTIONS = [
    ("What does my bank owe me?", "owed", "en"),
    ("The ATM gave no cash and the money came back late. Can I claim something?", "owed", "en"),
    ("बैंक को मुझे कितने पैसे देने हैं?", "owed", "hi"),
    ("ATM se cash nahi nikla tha, paisa late aaya, kya bank compensation dega?", "owed", "en"),
    ("What am I subscribed to?", "subscriptions", "en"),
    ("How much goes on autopay every month?", "subscriptions", "en"),
    ("मैं हर महीने किन चीज़ों के पैसे देता हूँ?", "subscriptions", "hi"),
    ("mere kitne subscription chal rahe hain", "subscriptions", "en"),
    ("Which subscriptions got more expensive?", "price_rises", "en"),
    ("Did anyone raise their price?", "price_rises", "en"),
    ("किस subscription की कीमत बढ़ी?", "price_rises", "hi"),
    ("kaunsa subscription mehnga ho gaya", "price_rises", "en"),
    ("Which subscriptions have stopped charging me?", "stopped", "en"),
    ("Did my gym membership actually get cancelled?", "stopped", "en"),
    ("कौन सा subscription बंद हो गया?", "stopped", "hi"),
    ("kaunsa subscription cancel ho chuka hai", "stopped", "en"),
    ("What did the bank charge me?", "charges", "en"),
    ("Was I fined for a failed payment?", "charges", "en"),
    ("बैंक ने कितना charge काटा?", "charges", "hi"),
    ("bank ne kis cheez ke paise kaate", "charges", "en"),
    ("What is my salary?", "other", "en"),
    ("Should I buy gold this year?", "other", "en"),
    ("मेरे खाते में कितना balance है?", "other", "hi"),
    ("kal mausam kaisa rahega", "other", "en"),
]

# The four suggested questions on the page, in the other nine languages
for code, words in json.loads((HERE / "web" / "words.json").read_text(encoding="utf-8")).items():
    QUESTIONS += [(question, topic, code) for question, topic in zip(words["tries"], ("price_rises", "charges", "subscriptions", "stopped", "owed"))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    client = connect()
    right = asked_again = 0
    for question, expected, language in QUESTIONS:
        topic, sure = choose_topic(question, client, language)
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
