<div align="center">

<img src="docs/logo.svg" width="88" alt="Bakaya logo">

# Bakaya

**What your bank may owe you.**

[![Try it live](https://img.shields.io/badge/Try_it_live-Bakaya-ffb938?style=for-the-badge&labelColor=123029)](https://where-did-my-money-go-lv99.onrender.com)

![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![11 languages](https://img.shields.io/badge/languages-11-ffb938?labelColor=123029)
![263 tests passing](https://img.shields.io/badge/tests-263_passing-1f883d?logo=pytest&logoColor=white)

[**Try it live**](https://where-did-my-money-go-lv99.onrender.com) · [Watch it (57 seconds, in Hindi with English captions)](https://youtu.be/nPLLj-TzqsE) · [How it works](#how-it-works) · [Run it](#run-it) · [Limits](#limits)

![Sliding over the days to see what a bank may owe, then Bakaya saying in Hindi that ₹2,000 came back 18 days later and the bank may owe ₹1,300, with each word lighting up as it is spoken](docs/demo.gif)

</div>

In India, when a cash machine takes your money but gives no cash, the bank has 5 days to return it. After that it must pay you ₹100 for every day of delay, [without being asked](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13807). The same limit and amount apply to a failed UPI or card payment to a shop. RBI set this in 2019 and issued it again on 24 December 2026, in its Digital Payments – Customer Protection Directions.

Bakaya reads a bank statement, even from a phone photo. It finds failed payments that came back late, counts the days, tells you out loud in 11 languages what you may be owed, and writes the letter to your bank. It also finds your subscriptions, the ones that got more expensive, and the bank's charges.

| | |
|---|---|
| **Hackathon** | Sarvam Year-End Hackathon, 25 to 30 December 2026 |
| **Track** | Save More Money |
| **State** | Live, and the main feature works |
| **Final score** | On 29 made-up statements kept back until the end: all 1,331 rows read, all 103 subscriptions and all 36 bank charges found, nothing added by mistake. [What that does and doesn't show](#final-score). Finding late money has no score yet |
| **Sarvam products** | Document AI, Sarvam 105B, Bulbul, Saaras, Prism, Dictate, Sarvam Translate and Token Factory. [What each one does, and how far it was tested](#what-works-today) |
| **Who does the adding up** | Plain Python, never the AI |
| **The name** | *Bakaya* means money that is still owed. Usually it's you who owes it. Sometimes it's your bank. The project started as "Where did my money go?", so the repo and the link have that name |

## Try it in 30 seconds

1. Open [the live page](https://where-did-my-money-go-lv99.onrender.com). The first visit can take a minute, because the free server sleeps.
2. Tap a language to hear the example in it, then press **Try a sample statement**. The statement is invented.
3. Choose **No cash came out**, then follow the gold ring: **Play answer**, then **Write my claim**.

**Why it matters.** RBI's ombudsman offices received 3,67,855 complaints in 2025-26, up 24% in a year ([Moneylife](https://www.moneylife.in/article/digital-payment-failures-and-loan-closure-woes-drive-rbi-ombudsman-complaints-to-368-lakh/82351.html)). Payments were the largest group in RBI's study of the complaints. Within that group (21.6% of the sample), about 23% were payments that failed after the money had left the account, and 16% were disputes over cash withdrawals. The biggest part, 40.5%, was refunds and chargebacks from shops, which Bakaya doesn't cover. The rule exists, but you have to know about it, spot two lines weeks apart, count the days and write to the bank. This app does those four things.

## What the bank may owe you

`owed.py` looks for a payment and its return: the same amount, with the same reference number or the same text, and a word such as REVERSAL. It counts the days, takes off the 5 that RBI allows, and multiplies the rest by ₹100. If the bank already paid compensation, that is taken off too.

A statement shows that money came back, not why. So the page asks first: "Did the cash come out?" The two buttons look the same, so it doesn't push either answer, and you can change yours. If you say the payment didn't fail, no later answer gives an amount for it. If you type "What does my bank owe me?" before answering, the reply starts from "If that payment failed". The wording stays "may owe you". A shop's refund, a cancelled order and a return on the fifth day are not counted, and there are tests for each.

What it leaves out, on purpose:

- **UPI payments to a person** have a shorter limit, 1 day. A statement doesn't say which kind a payment was, so UPI payments get 5 days. The amount can be too low because of this, and one that came back after 2 to 5 days is missed.
- **Which days count.** For cash machines, [RBI's own questions and answers](https://www.rbi.org.in/scripts/FS_FAQs.aspx?Id=75) say calendar days. We found no such line for UPI and cards. This counts calendar days for all of them, and the page says your bank may count differently.
- **Which bank pays** for a UPI or card payment. The rule doesn't name it. Your own bank is the place to ask.
- **IMPS, NACH and wallets**, which have their own rules, and money that never came back.
- **Whether the bank has another reason.** The dates on a statement can differ from the real ones. The letter asks the bank to check. It doesn't accuse anyone. This is not legal advice.

Other tools may do something similar. We looked for one that reads an Indian statement, works out this amount and writes the letter, and didn't find one we could open and check.

## The letter

The first version let Sarvam 105B write the whole letter around gaps for the dates and amounts. It passed every check in the code. Then we read all 11 letters, and the one in Odia had the two dates the wrong way round. A second model had read it too and didn't stop it.

So the facts no longer depend on an AI. Python writes the first two sentences: what was taken, when it came back, and the 5-day limit. 105B writes only the request that follows, with gaps for the compensation and the rule's number. The code throws away a request with numbers of its own, English left in another language, or a sentence cut short. Gemma 4 then reads it and can ask for a new one. Two are written at the same time, because one can take a minute.

You still have to read the letter before you send it. Speakers of the languages have not checked the wording.

## How it works

```mermaid
flowchart LR
    A["Statement<br/>PDF, scan or photo"] --> B["Document AI<br/>reads the rows"]
    B --> C["Python<br/>checks every balance, counts the days,<br/>works out the amounts"]
    Q["Your question<br/>typed or spoken"] --> S["Saaras<br/>if spoken"] --> P["Prism<br/>picks the topic"]
    P --> C
    C --> V["Bulbul<br/>speaks the answer"]
    C --> L["Sarvam 105B<br/>writes the request<br/>in the letter"]
```

1. Document AI reads the rows of the statement.
2. Python checks that every balance follows from the row before. If one doesn't, something was misread.
3. Python finds late returns, subscriptions, price rises and charges.
4. You ask a question. If it is not in English or Hindi, Sarvam Translate turns it into English first. Prism picks which of six topics it is about. If it is less than 60% sure, the app asks again instead of guessing.
5. Python fills in the answer, and Bulbul speaks it.

On the web page, the words light up as they are spoken, like song lyrics. Saaras supplies the time of each word. Until those times arrive, the page uses a guess based on how long each word is.

The AI reads, picks a topic and speaks. It never adds anything up and never writes the answer to your question, so a wrong amount in the text is a misread row or a bug in this code. Prism only sees the question, not the statement.

## Cancelling a subscription

Each active subscription has a "Help me cancel" button. Sarvam 105B writes the message in your language, but it never sees the company, the amount or the date. It leaves gaps, and Python fills them from the statement. A message that misses a gap, adds a number of its own or uses the wrong alphabet is thrown away. Nothing is sent: you read it, copy it and send it yourself.

## Why questions are translated first

On 25 December three of the four suggested questions were tried on the live site in Hindi and the nine other Indian languages. Prism got 4 of those 30 wrong or was unsure: one each in Tamil and Kannada, and two in Malayalam. Now Sarvam Translate turns questions in those nine languages into English first. That fixed Malayalam. The Tamil and Kannada questions could also mean "which subscription is expensive?", so they were reworded, and the description of the price rise topic was made wider. The latest try of each suggested question reached the right topic in all nine languages, though 19 of the 36 were not tried again after that last change. They were fixed on the same questions, so other wordings can still go wrong.

## Saaras or Dictate?

Both turn speech into text. Saaras writes down what it hears. Dictate writes down what the person meant, so "what did the bank, no sorry, which subscriptions got more expensive?" should become one question. The app listens with Saaras first and tries Dictate only when Prism is unsure of the topic.

`compare_listening.py` tests that choice. Both listen to the same clips: spoken clearly, with background noise, and with the person changing their mind halfway. The score is how often the question reaches the right topic, because that decides the answer. It also records the time each one takes. The speaker is a computer voice, so real people will be harder for both.

Run on 25 December 2026 in English, Hindi and Tamil. "Dictate, told" is Dictate with an instruction to write only the question the person ended with. The time is for each clip.

| Question | Clips | Saaras | Dictate | Dictate, told |
|---|---|---|---|---|
| clean | 12 | 12 right, 0.4 s | 12 right, 0.6 s | 12 right, 0.7 s |
| hiss | 12 | 12 right, 0.4 s | 12 right, 0.6 s | 12 right, 0.7 s |
| loud hiss | 12 | 11 right, 0.4 s | 11 right, 0.5 s | 9 right, 0.7 s |
| changed | 16 | 13 right, 0.4 s | 14 right, 0.6 s | 16 right, 0.8 s |

- **When people change their mind, the instruction helps.** Without it, Dictate often kept the part they took back.
- **In loud noise, the instruction hurts.** Twice, Dictate wrote "not mentioned" instead of a question.
- **So the app uses both.** Saaras listens first because it is faster and did better in noise than Dictate with the instruction. If Prism is less than 60% sure of the topic, Dictate listens again with the instruction. Going by the log, this would get 15 of the 16 changed questions right. The last one is still wrong, because Prism was 79% sure of the wrong topic.

These are small numbers, and the voice is a computer's. An easier version of the test, run earlier the same day, was a draw at 31 of 32 each. The combined setup has not been tried with a real person's voice yet.

## What works today

| Part | Sarvam product | State |
|---|---|---|
| Fake statements with an answer key | - | Done: 30 easy and 18 messy statements |
| Reading the PDF | Document AI | Works. All 404 rows of the 10 practice statements were read correctly |
| Finding subscriptions and charges (`money.py`) | none, plain Python | Works on the practice statements. See the scores below |
| Finding failed payments that came back late (`owed.py`) | none, plain Python | Works on three practice statements that Sarvam read, one of them a phone photo. Not tried on a real person's statement |
| Writing the letter to the bank | Sarvam 105B | Works on the live site. Python writes the sentences with the dates and amounts, and 105B writes the request. See "The letter" |
| Checking the letter before you see it | Token Factory (Gemma 4) | A second model reads each letter to the bank and can ask for a new one. Tested with stand-ins |
| Speaking the answer in 11 languages | Bulbul | Works in all 11. The check that amounts are spoken correctly has only been run in English and Hindi |
| Checking that the voice says amounts correctly | Saaras | Works. The first 4 clips, 2 English and 2 Hindi, were all correct |
| Tapping a language on the first page to hear the example in it | Bulbul | Each clip is made once and kept until the server restarts |
| Asking a question, typed or recorded, and hearing the answer in 11 languages | Prism, Saaras, Bulbul | One typed question was asked in each language on the live site on 25 December: all 11 were matched to the right topic and answered with the right amount. Recorded questions have not been run on the real service yet |
| Trying again when a recorded question is unclear | Dictate | Dictate works in the comparison below. This step on the web page has only been tested with stand-ins |
| Turning questions into English before matching them | Sarvam Translate | Works on the live site. See "Why questions are translated first" |
| Writing a message to cancel a subscription | Sarvam 105B | Works on the live site. Tried in 8 languages on 25 December, each with the right company, amount and date. Speakers of the languages have not checked the wording |
| Comparing Saaras and Dictate on the same clips | Saaras, Dictate, Bulbul, Prism | Done. See "Saaras or Dictate?" |
| Dubbing the demo video | Dubbing (Content Studio) | Script ready, not run yet |
| Web page | - | Online: https://where-did-my-money-go-lv99.onrender.com. The first visit can take a minute, because the free server sleeps |

## Final score

29 statements were kept back while the code was written. Each set was scored once, on 28 December 2026, with Document AI reading the files.

| What | 20 easy | 9 messy | Missed | Wrongly added |
|---|---|---|---|---|
| Rows read | 823 of 823 | 508 of 508 | 0 | 0 |
| Subscriptions | 71 of 71 | 32 of 32 | 0 | 0 |
| Bank charges | 22 of 22 | 14 of 14 | 0 | 0 |
| Price rise and cancelled flags | 71 of 71 | 32 of 32 | 0 | - |

The messy ones are three clean PDFs, three scans and three phone photos, in three layouts.

**What it shows:** Document AI read every row, even in the scans and photos, and the subscription and charge rules work on statements they were not written for.

**What it doesn't show:** how the app does on a real bank's statement. The same scripts made these and the practice ones, so the wording is familiar. The scans and photos are imitations. **Finding money that came back late is not part of this score.** That was only checked on three statements and small tests. The project's own tests had also opened these 29 files before, to check that no late payment was reported by mistake and that the balances add up. They were never scored for subscriptions or charges until this run.

## Practice score

Run on 24 December 2026, with Document AI reading the PDFs. These are the statements the code was built on.

| What | Correct | Missed | Wrongly added |
|---|---|---|---|
| Rows read from the PDF | 404 of 404 | 0 | 0 |
| Subscriptions | 31 of 31 | 0 | 0 |
| Bank charges | 14 of 14 | 0 | 0 |
| Price rise and cancelled flags | 31 of 31 | 0 | - |

A perfect score mostly shows that these statements are easy: they are clean PDFs with one layout. So there is a second set, made to break the app.

## Messy statements

18 statements, 9 to practise on and 9 kept back. They have three other bank layouts, each as a clean PDF, a scan and a phone photo. Companies are cut short or renamed from month to month, payments arrive late, and some payments look like subscriptions but are not: rent without the word "rent", money sent home, loans, investments and electricity.

Document AI read all 474 rows of the practice set correctly, including the scans and photos. The rules in `money.py` were the problem.

| Messy practice set, read by Document AI, 25 December 2026 | First version | After the fix |
|---|---|---|
| Rows read | 474 of 474 | 474 of 474 |
| Subscriptions found | 5 of 30 | 30 of 30 |
| Listed as a subscription by mistake | 10 | 0 |
| Bank charges found | 7 of 18 | 18 of 18 |

The fix was made with these 9 statements, so a perfect score on them proves little. The 9 messy statements kept back are a fairer test. They are in the [final score](#final-score).

What changed:

- **A subscription is something you gave permission to charge you automatically.** The bank marks these payments: a mandate, an autopay, or a standing instruction on a card. Rent and money sent home don't have that mark.
- **Each company is followed from month to month**, even when the bank spells its name differently. Two companies with similar names stay apart, because their payments fall in the same month.
- **Payments may come late**, as long as they are 20 to 40 days apart.

## Statements in the style of big banks

All the statements above use payment lines made up for this project. `data/bank_style` has two more, with lines written the way big Indian banks write them, such as `ME DC SI 524181XXXXXX4471 DHUNBOX SI` and `DEBIT-ACHDr NMNA00000000014238 KHABARDAILY-`. They come from general knowledge, not from a real person's statement, and the banks and companies are invented. One is a PDF with a password, the other a phone photo.

The rules in `money.py` did badly at first, even when given the correct rows:

| Two bank-style statements, correct rows used | Before | After the fix |
|---|---|---|
| Subscriptions found | 4 of 6 | 6 of 6 |
| Listed as a subscription by mistake | 1 | 0 |
| Bank charges found | 2 of 5 | 5 of 5 |

Again, the fix was made with these two, so real statements will still bring surprises. The older practice sets still score the same. Sarvam has since read the locked PDF, and the app gave the right three charges for it. The photo has not been read by Sarvam yet.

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
| Score the messy practice statements | `python score.py --messy` |
| Final score | `python score.py --test` and `python score.py --messy --test` |
| Open the web page | `uvicorn app:app --port 8000`, then go to http://localhost:8000 |
| Save Sarvam's readings of the practice statements | `python save_readings.py` |
| Write the letter to the bank | `python claim.py data/owed_practice/statement_01.pdf --language ta` |
| Use your own statement, on your own computer | `python mine.py`, then go to http://localhost:8000 |
| Ask a question | `python ask.py data/practice/statement_01.pdf "Which subscriptions got more expensive?"` |
| Ask in another language | add `--language ta`, for example |
| Ask with a recording | `python ask.py data/practice/statement_01.pdf --audio question.wav` |
| Check that questions reach the right topic | `python check_questions.py` |
| Say something | `python voice.py --language hi "आपने 14 नवंबर को ₹519 दिए।"` |
| Check the voice, English and Hindi | `python check_voice.py` |
| Try every language, 2 clips each | `python check_voice.py --language all --few` |
| Compare Saaras and Dictate | `python compare_listening.py` |
| Turn the answers back into English, to check the wording | `python check_translations.py` |
| Write a cancellation message | `python cancel.py data/practice/statement_01.pdf "Streamkaro Media" --language ta` |
| Dub the demo video, about ₹40 a minute for each language | `python dub_video.py demo.mp4 --language hi ta` |
| Run the tests, free | `python -m pytest` |

Languages: `en` English, `hi` Hindi, `bn` Bengali, `gu` Gujarati, `kn` Kannada, `ml` Malayalam, `mr` Marathi, `od` Odia, `pa` Punjabi, `ta` Tamil, `te` Telugu.

## What is saved on your computer

| Folder | What is in it |
|---|---|
| `cache/` | What Sarvam read and heard, as small text files. The same statement or clip is never paid for twice |
| `audio/` | Only the clips that failed the check, so you can listen to them. Clips that pass are deleted. Add `--keep` to keep them all |
| `videos/` | Dubbed copies of the demo video |

None of these folders go to GitHub, and they can be deleted at any time. To make new clips, add `--again`.

## Your own statement

`python mine.py` opens the same page with an "Upload my statement" button. It takes a PDF, JPG or PNG in rupees, and it can open a PDF that has a password. After reading, it says how many rows may have been misread, because their balance doesn't follow from the row before.

- **It runs only on your computer.** The public demo never loads `mine.py`, so it has no upload.
- **Your statement does go to Sarvam**, because Document AI reads it. Sarvam's guide says files are kept for 45 days by default. The answers, with their amounts, go to Bulbul to be spoken.
- **This program saves nothing from it.** The file and its rows stay in memory until you stop the program. While it runs, a file is recognised by its SHA-256 fingerprint, so opening the same one again doesn't cost credits twice. Any password is removed on your computer and is never sent.
- **To try it with invented data**, use `data/bank_style/locked.pdf` (password `sample2026`) or `data/bank_style/photo.jpg`.
- **It has not been tried on a real bank's statement yet.** It was tested with invented ones and a stand-in for Sarvam. Real banks write payments in ways the rules may not know.

## Why the samples open quickly

The free server forgets what it has read whenever it restarts, and Document AI needs 10 seconds or more for a statement. So `save_readings.py` puts what Sarvam really returned for the 22 practice statements in `data/readings`, mistakes included, and the page uses that. A statement whose file has changed, or that has no saved reading, is read by Sarvam live. Questions, answers and voices are always live, and so is a statement you upload yourself.

## The web page

It offers practice statements as phone photos, scans and clean PDFs. It has no upload, so nobody can send a real bank statement to a public demo, and it links to [how to use your own](#your-own-statement) instead. The payments behind an answer are shown right under it. Questions are limited to 15 a minute and 200 a day to protect the credits. `render.yaml` holds the settings for hosting it on Render. The key is entered there, never in the code.

## The statements are invented

There are 30 easy ones, 10 to practise on and 20 kept back for the final score, and 18 messy ones. The bank, the companies and the people don't exist. No real bank statement is used to build or test this project.

Some rows are there to cause mistakes: rent, salary and mutual fund payments repeat every month but are not subscriptions, and many people shop in the same place several times.

## Checking the wording

`check_translations.py` had Sarvam Translate turn 90 answers in 10 languages back into English on 25 December. Every number survived. Reading the pairs showed two things:

- In Bengali, Gujarati, Kannada and Malayalam, ₹1,073 came back as $1,073. The script only compared numbers, so it said "ok". Now it checks the ₹ sign too. The "In English" button on the page no longer uses a translation: Python writes the English answer from the same numbers.
- "None of your subscriptions got more expensive" often came back as "is not expensive". That sentence now says "the price has not gone up" in six languages. Two other sentences were reworded as well, one in Gujarati and one in Malayalam.

A second run gave the same four $ signs, now caught, so 86 of 90 passed. The reworded sentences came back with the right meaning, except the Kannada one ("none of your subscription prices are high"), which has been reworded again and not rechecked.

## Limits

- **Finding late money has no score.** It was checked on three statements and with small tests, all written by the same person who wrote the rules. Banks write a returned payment in many ways, and some will be missed. When nothing is found, the app says that it can miss one.
- If the same machine was used twice, or a fee is inside the amount, a late return can be missed.
- Charges can be incomplete: GST on a separate line is not added, and a charge that was given back still counts.
- Two price rises in one subscription, or three plans from one company, are missed.
- The sample people are a narrow group: mostly salaried, with subscriptions, and the late-payment samples all pay the same devotional TV channel. There is no sample with a very low balance, daily wages or benefits.
- The rules in `money.py` find payments about a month apart. Yearly and weekly subscriptions are missed, and so is one that changed price after a single payment.
- A subscription you pay by hand each month, or by an ordinary card payment the bank doesn't mark as automatic, is missed.
- Loans, investments and insurance are left out when the text says so. One with an unusual name could still be listed as a subscription. Check before you cancel anything.
- All the statements were made by scripts, and the scans and photos are imitations. A good score here does not prove that it works on a real bank's statement.
- The answers and page text in Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil and Telugu were written by AI. Nobody who speaks those languages has checked them yet. The wording is in `phrases.py` and `web/words.json`.
- A few labels on the page stay in English in those nine languages.
- `check_translations.py` finds sentences that say the wrong thing. It can't tell whether a correct sentence sounds natural.
- The voice check uses one AI to test another. A mismatch can be the listener's mistake, so failed clips are kept for a person to hear.
- The test sentences in the nine languages other than English and Hindi have not been checked by someone who speaks them. If Saaras writes a number in words in one of those languages or in Hindi, the result is "unclear", not wrong.

---

<img src="docs/hackathon-card.png" width="480" alt="Sarvam Year-End Hackathon card: Shreyansh Agrawal, building Bakaya, Save More Money">
