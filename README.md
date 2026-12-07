# Memento

**A memory journal for people living with Alzheimer's. Ask it a question and it answers from your own past entries, gently and in your own life's terms.**

[![Explainer site](https://img.shields.io/badge/explainer-site-A8461F)](https://memento-revuc.netlify.app) [![License: MIT](https://img.shields.io/badge/license-MIT-6A5F55)](LICENSE)

<p align="center">
  <img src="site/assets/pipeline.svg" alt="Pipeline: a question is logged, turned into keywords with KeyBERT, expanded with Wikipedia and ConceptNet, matched against journal entries with vector search, and answered by GPT-3.5 with the most relevant date." width="100%">
</p>
<p align="center"><em>How Memento turns "Who is Dave?" into a warm, dated reminder drawn from the patient's own journal.</em></p>

> Built in a weekend at [RevolutionUC 2024](https://revolutionuc2024.devpost.com/) (February 2024). **Winner: 3rd Place Overall, Best Social Impact Hack, Best Digital Solution to Improve the Clinical Trial Process (Medpace), and Best Use of Postgres (Tembo).**

## The problem

A person with Alzheimer's can wake up to a note that says "Call Dave" and not know who Dave is. Caregivers fill the gaps by repeating the same answers, and clinicians see the patient for minutes at a time, with little record of how they're doing day to day. We built Memento around one question: could a journal act as a patient's long-term memory, answer them in a reassuring voice, and give their care team a record of how their memory is changing?

## What it does

- **Journal.** The patient (or a caregiver) records entries with text, photos and dates. The home page shows recent days, and a library view groups them by week, month and year.
- **Ask.** In the chat, the patient asks a plain question ("Who is Dave?"). Memento answers in the second person ("Dave is your son…"), grounded in their own entries, and points to the most relevant date.
- **Doctor view.** Every question is logged. How often a patient re-asks the same thing is a simple, honest signal of progression that a care team can review.

## How it's built

| Layer | What we used |
|---|---|
| Frontend | React web app, sized for mobile; full UX prototyped in Figma |
| API | Python + Flask (`backend/server.py`) |
| Storage + search | Postgres on Tembo, with `pg_vectorize` for semantic search over entries |
| Retrieval | KeyBERT keywords → lemmatized (NLTK) → expanded with Wikipedia intros and ConceptNet relations |
| Answering | GPT-3.5-turbo, prompted to answer in the second person and return `[date, summary]` |

**Why expand the query?** Patients ask short, vague questions. A query like "burritos" should also find the entry about shopping for rice, beans and tortillas at Kroger. Expanding keywords through Wikipedia and ConceptNet before the vector search widens recall over a small personal journal.

**My part:** I worked across the backend and frontend, focused on setting up `pg_vectorize` on Tembo and making semantic search over the journal work well.

## Demo data

`scripts/seed_journal.py` loads a fictional week of entries from a patient whose son, Dave, helps him reconnect with memories through notes, photos and cooking burritos together. A sample answer from the demo:

> *"Dave is more than a son; he's your bridge to the past and your guide in the present. He encourages you to remember things that once brought joy, like making burritos, and he patiently helps you through moments of confusion."* (2021-10-05)

## Run it

You need Python 3.11, a Postgres database with the `pg_vectorize` extension, and an OpenAI API key.

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # fill in DB_HOST, DB_PASSWORD, OPENAI_API_KEY, then export them
python server.py        # serves on http://localhost:6000
```

The database expects a `journal` table (`entrydate`, `linktoimage`, `entrytext`, `lastwrite`), a `questions` table (`question`), and a `pg_vectorize` job named `find_content` over `journal.entrytext`. Load the demo week with `python scripts/seed_journal.py`.

| Endpoint | Purpose |
|---|---|
| `GET /answer_question?question=…` | Answer a question from the journal |
| `GET /get` | All journal entries |
| `POST /insert` | Add an entry (`linktoimage`, `entrytext`, `lastwrite`) |
| `GET /questions` | Question log for the doctor view |

## What's next

- A native iOS app built from the Figma prototype, with location-tagged and photo entries.
- Fuller caregiver and doctor views, including linking vitals to cognitive signals.
- Hosting the retrieval service in the cloud so it can serve many patients at once.
- Medication reminders and routine suggestions drawn from journal, location and doctor notes.

## Repo layout

```
backend/
  server.py           Flask API + retrieval pipeline
  requirements.txt
  .env.example
scripts/
  seed_journal.py     loads the 7-day demo journal
docs/
  hackathon-writeup.md   the original weekend write-up
site/                 one-page explainer (deployed on Netlify)
```

## Acknowledgements

Built with Arya Garg, Raihan Rafeek and Grant Kilgard. Thanks to the Next Innovation Scholars (NIS) workshop, whose futures exercise shaped the idea. The project was inspired by Grant's grandfather, Jere, and his grandmother's advocacy in Cincinnati.

## License

MIT. See [LICENSE](LICENSE).
