# Where did my money go?

Give it a bank statement PDF. It lists the subscriptions you are paying for, the ones that got more expensive, and the bank charges you may have missed. It is meant to tell you the answer out loud, in your language.

Built for the Sarvam Year-End Hackathon, 25 to 30 December 2026.

**Status: started, not finished. There are no full scores yet.**

| Part | Sarvam product | State |
|---|---|---|
| Fake statements with an answer key | - | Done: 30 statements |
| Reading the PDF | Document AI | Works. The first real run read all 44 rows of one statement correctly. The other 29 are not scored yet |
| Finding subscriptions and charges (`money.py`) | none, plain Python | Works on the 10 practice statements when given the correct rows. Not yet scored on rows read by Document AI, or on the 20 test statements |
| Speaking the answer in 11 languages | Bulbul | Works in English and Hindi. The other 9 have not been run yet |
| Checking that the voice says amounts correctly | Saaras | Works. The first 4 clips, 2 English and 2 Hindi, were all correct |
| Asking a question, typed or recorded, and hearing the answer in English or Hindi | Prism, Saaras, Bulbul | Written and tested against a stand-in server, not yet run on the real service |
| A web page | - | Not started |

## How it works

1. Document AI reads the rows of the statement.
2. Python checks that every balance follows from the row before. If one doesn't, something was misread.
3. Python finds the subscriptions, price rises and charges.
4. You ask a question. Prism picks which of five topics it is about. If it is less than 60% sure, the app asks again instead of guessing.
5. Python fills in the answer, and Bulbul speaks it.

The AI reads, picks a topic and speaks. It never adds anything up and never writes the answer, so a wrong amount in the text is a misread row or a bug in this code. Prism only sees the question, not the statement.

## Does the voice say the right amount?

A wrong amount spoken with confidence is worse than no voice at all, so there is a test for it. Bulbul says a sentence such as "You paid ₹17.70 on 13 November". Saaras writes down what it heard. The script compares the amount and the date with what it should have said.

The first run marked both English clips "unclear". The voice was right: Saaras had written "seventeen point seven rupees" and the script could only read digits. It now reads English numbers written as words too.

## Run it

You need Python 3.10 or later and a Sarvam key from indus.sarvam.ai.

```
python -m venv .venv
.venv\Scripts\activate          # on Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # on Mac or Linux: cp .env.example .env
```

Put your key in `.env`. That file is never uploaded to GitHub.

| What | Command |
|---|---|
| Read one statement | `python read_statement.py data/practice/statement_01.pdf` |
| Score the practice statements | `python score.py` |
| Check `money.py` only, free | `python score.py --no-ai` |
| Final score | `python score.py --test` |
| Ask a question | `python ask.py data/practice/statement_01.pdf "Which subscriptions got more expensive?"` |
| Ask in Hindi | add `--language hi` |
| Ask with a recording | `python ask.py data/practice/statement_01.pdf --audio question.wav` |
| Check that questions reach the right topic | `python check_questions.py` |
| Say something | `python voice.py --language hi "आपने 14 नवंबर को ₹519 दिए।"` |
| Check the voice, English and Hindi | `python check_voice.py` |
| Try every language, 2 clips each | `python check_voice.py --language all --few` |
| Run the tests, free | `python -m pytest` |

Languages: `en` English, `hi` Hindi, `bn` Bengali, `gu` Gujarati, `kn` Kannada, `ml` Malayalam, `mr` Marathi, `od` Odia, `pa` Punjabi, `ta` Tamil, `te` Telugu.

## What is saved on your computer

| Folder | What is in it |
|---|---|
| `cache/` | What Sarvam read and heard, as small text files. The same statement or clip is never paid for twice |
| `audio/` | Only the clips that failed the check, so you can listen to them. Clips that pass are deleted. Add `--keep` to keep them all |

Neither folder goes to GitHub, and both can be deleted at any time. To make new clips, add `--again`.

## The statements are invented

There are 30: 10 to practise on and 20 kept back for the final score. The bank, the companies and the people don't exist. No real bank statement is used in this project. Don't upload yours.

Some rows are there to cause mistakes: rent, salary and mutual fund payments repeat every month but are not subscriptions, and many people shop in the same place several times.

## Limits

- The rules in `money.py` find payments about a month apart. Yearly and weekly subscriptions are missed, and so is one that changed price after a single payment.
- Rent, salary, loan and mutual fund payments are left out by words in the description. Rent paid to a landlord without the word "rent" would be listed as a subscription.
- All 30 statements share one clean layout, made by the same script. A good score here does not show that it works on a real bank's statement, a scan or a photo.
- Answers are in English and Hindi only. The voice can speak nine more languages, but the answers have not been written in them.
- The voice check uses one AI to test another. A mismatch can be the listener's mistake, so failed clips are kept for a person to hear.
- The test sentences in the nine languages other than English and Hindi have not been checked by someone who speaks them. If Saaras writes a number in words in one of those languages or in Hindi, the result is "unclear", not wrong.
