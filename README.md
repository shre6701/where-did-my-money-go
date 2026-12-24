# Where did my money go?

Give it a bank statement PDF. It lists the subscriptions you are paying for, the ones that got more expensive, and the bank charges you may have missed.

Built for the Sarvam Year-End Hackathon, 25 to 30 December 2026.

**Status: started, not finished. There are no full scores yet.**

| Part | State |
|---|---|
| Fake statements with an answer key | Done |
| Reading the PDF with Sarvam Document AI | Works. First real run read all 44 rows of one statement correctly. The other 29 are not scored yet |
| Finding subscriptions and charges (`money.py`) | Not written yet |
| Voice in 11 languages, and a check that it says amounts correctly | Works in English and Hindi on the first 4 clips. The other 9 languages have not been run yet |
| Asking questions by voice | Not started |

## How it works

1. Sarvam Document AI reads the rows of the statement.
2. Python checks that every balance follows from the row before. If one doesn't, something was misread.
3. Python finds the subscriptions, price rises and charges.

4. Bulbul speaks the answer. `check_voice.py` tests this part: Saaras writes down what Bulbul said, and the script compares the amount and the date with what it should have said.

The AI reads and speaks. It never adds anything up, so a wrong total is a bug in this code and can be tested.

## The statements are invented

There are 30: 10 to practise on and 20 kept back for the final score. The bank, the companies and the people don't exist. No real bank statement is used in this project. Don't upload yours.

Some rows are there to cause mistakes: rent, salary and mutual fund payments repeat every month but are not subscriptions, and many people shop in the same place several times.

## Limits

The test sentences in the nine languages other than English and Hindi have not been checked by someone who speaks them. If Saaras writes a number in words in any language but English, the result is "unclear", not wrong.

All 30 statements share one clean layout, made by the same script. A good score here does not show that it works on a real bank's statement, a scan or a photo.

## Run it

You need Python 3.10 or later and a Sarvam key from indus.sarvam.ai.

```
pip install -r requirements.txt
cp .env.example .env        # on Windows: copy .env.example .env
python read_statement.py data/practice/statement_01.pdf
python -m pytest
python score.py --no-ai     # checks money.py only, free
python score.py             # practice statements
python score.py --test      # final score
python check_voice.py --language hi ta --few   # does the voice say amounts correctly? "all" runs 11 languages
```

Put your key in `.env`. That file is never uploaded to GitHub.
