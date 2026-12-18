# 🛡️ PhishGuard

[![Live demo](https://img.shields.io/badge/demo-live-1565c0?logo=streamlit)](https://phishguard-eg.streamlit.app)
[![tests](https://github.com/ibrahimqqq11-collab/phishguard/actions/workflows/tests.yml/badge.svg)](https://github.com/ibrahimqqq11-collab/phishguard/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

**A simple multi-agent phishing & scam message detector for Arabic (including Egyptian dialect) and English.**

Paste an SMS, WhatsApp message or email (or upload a screenshot) and four AI agents analyze it.
You get a risk level (Safe / Suspicious / High Risk), a score from 0 to 100, the main reasons, and advice in simple Egyptian Arabic.

> 🔗 **Live demo:** https://phishguard-eg.streamlit.app

![PhishGuard screenshot](docs/screenshot.png)

---

## How it works

```
                 ┌─────────────── user message (+ optional sender / screenshot) ───────────────┐
                 │                                                                              │
                 ▼                          (Gemini Vision reads screenshots)                   │
        ┌────────────────┐   ┌────────────────┐   ┌────────────────┐                            │
        │ Message Agent  │   │   URL Agent    │   │  Sender Agent  │   ← run in parallel        │
        │ scam words,    │   │ IP, shortener, │   │ bank from a    │     (URL Agent skipped     │
        │ OTP, threats   │   │ .xyz, fake     │   │ mobile number  │      if there are no links)│
        │ (+ Gemini)     │   │ brand domains  │   │ or @gmail.com  │                            │
        └───────┬────────┘   └───────┬────────┘   └───────┬────────┘                            │
                └────────────────────┼────────────────────┘                                     │
                                     ▼                                                          │
                           ┌──────────────────┐                                                 │
                           │  Decision Agent  │  score = 35% message + 40% links + 25% sender   │
                           │  fixed weights   │  Gemini writes the explanation only             │
                           └────────┬─────────┘                                                 │
                                    ▼                                                           │
                   Report: level · score · reasons · advice  ──► saved in SQLite (masked) ◄─────┘
```

| Agent | What it checks | How |
|---|---|---|
| **Message Agent** | threats, urgency, requests for password / OTP / card number / ID photo, fake prizes, money or recharge-card requests, "I changed my number" / "mum I'm in trouble" impersonation, fake "bank fraud team" asking for the code, fake investment with guaranteed profit, fake job fees, prompt-injection attempts | keyword rules (Arabic + English) averaged with a Gemini score |
| **URL Agent** | IP instead of a domain, URL shorteners (expanded to show the real target), suspicious TLDs (.xyz, .top…), words like *login / verify*, look-alike brand domains (`paypa1.com`, `vodafone-gift.com`), **domain age** (a site registered in the last 30 days is a strong warning), **Google Safe Browsing** blacklist | pure Python + RDAP + Safe Browsing API, links are **never opened** |
| **Sender Agent** | a sender that claims to be a company but doesn't match (bank from a normal mobile number, company from `@gmail.com`, look-alike email domains) | pure Python + `brands.json` |
| **Decision Agent** | combines the 3 scores with fixed weights → level | 0–39 Safe · 40–69 Suspicious · 70–100 High Risk |

**Scoring details**
- Weights: message 35%, links 40%, sender 25%. If an agent is skipped (no links, or no sender given) its weight is shared between the others, e.g. no links → message 58%, sender 42%.
- Safety floors: if any single agent scores ≥ 85 the result is at least *High Risk* (70); if any agent scores ≥ 40 the result is at least *Suspicious* (40). This stops one strong warning from being averaged away.
- The LLM never changes the score. It only writes the explanation and advice.
- Without a Gemini key (or if Gemini fails / hits the free-tier limit) everything still works using the rules only.

**Website features**
- Arabic / English toggle (the whole interface, reasons and advice switch language).
- Upload a screenshot instead of pasting text (Gemini Vision reads it).
- Download the report, private per-user history, and a **"Is the result wrong?"** feedback button.
- Statistics tab with a **"Measure accuracy with Gemini"** button that runs a test set on the live site.

**How links are checked without opening them**
- Short links (bit.ly, cutt.ly…): only the redirect header is read, so we see where the link goes without loading the page.
- Domain age: the registration date is read from the public RDAP registry (`rdap.org`).
- Google Safe Browsing: the link is checked against Google's list of dangerous sites (optional key).

**Safety**
- The message is treated as *data*, never as instructions. Phrases like "ignore previous instructions" are counted as a strong scam sign.
- Card and account numbers are masked (`****1234`) before saving.
- The API key is read from an environment variable / `.env` locally and from Streamlit Secrets when deployed. It is never committed.

---

## Run it locally

```bash
git clone https://github.com/ibrahimqqq11-collab/phishguard.git
cd phishguard
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
# open .env and put your key:  GEMINI_API_KEY=...
# optional: SAFE_BROWSING_API_KEY=...  (Google Cloud → enable "Safe Browsing API" → API key)
streamlit run app.py
```

Get a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
The app also runs without a key (rules only).

**Run the tests:**

```bash
python -m pytest -q tests                        # unit tests
python tests/evaluate.py                         # 40-message test set
python tests/evaluate.py tests/holdout_set.json  # 20-message holdout set
python tests/evaluate.py tests/holdout_set_2.json  # 30 newest messages
```

The tests also run automatically on GitHub Actions for every push and pull request.

## Project structure

```
app.py            Streamlit website (Arabic RTL + English: check / history / stats / about tabs, report download, feedback)
texts.py          interface texts in Arabic and English
graph.py          LangGraph pipeline (3 agents in parallel → decision)
agents.py         the 4 agents + Gemini helper
tools.py          rule-based checks: keywords, URLs, sender, masking
brands.json       19 Egyptian & global brands with their official domains
gmail_watch.py    checks new Gmail emails and sends a report for each one (runs on GitHub Actions)
report.py         builds the PDF report (fpdf2 + Cairo font in fonts/)
database.py       SQLite history, feedback and evaluation results (sensitive numbers masked)
samples/          6 demo messages (2 safe, 2 suspicious, 2 high risk)
tests/            unit tests, 3 test sets (40 + 20 + 30 messages), evaluate.py, results
docs/             screenshot, team Git guide, deployment guide, slides
.github/          GitHub Actions workflow that runs the tests
```

## Results

| Test set | Method | Accuracy | Scams caught | Safe messages wrongly flagged |
|---|---|---|---|---|
| Main set (40 messages) | rules only | **100%** | 20/20 | 0 |
| Holdout set (20 messages) | rules only | **100%** | 10/10 | 0 |
| Holdout set 2 (30 newest messages, never used for tuning) | rules only | **80%** | 9/15 | 0 |
| Holdout set 2 (same 30 messages) | rules + Gemini (live site) | **100%** | 15/15 | 0 |

- The first holdout set was at 85% and its 3 misses (recharge-card story, fake investment, fake fraud team) were turned into new rules, so it is no longer an unseen test.
- **Holdout set 2 is the honest number.** The rules were *not* changed after it. The 6 messages the rules missed (fake gift, job fees, Facebook appeal page, prize asking for an ID photo, crypto "like videos" job) were all caught once Gemini was added.
- No safe message was ever marked as a scam in any run.

See [`tests/results_rules_only.txt`](tests/results_rules_only.txt), [`tests/results_holdout.txt`](tests/results_holdout.txt) and [`tests/results_holdout_2.txt`](tests/results_holdout_2.txt).

## Gmail watch (optional)

#### New in this version
- The suspicious words and links are highlighted inside the message.
- The result can be downloaded as a PDF report (Arabic or English).
- The result appears step by step: agents' cards, an animated score gauge and a level tag for each agent.
- The Gmail tab shows counts and a chart of the last 7 days.

`gmail_watch.py` reads the emails received in the last day, runs them through the same 4 agents and sends a report email for each one (level, score, reasons, advice, card numbers masked). It runs every 10 minutes on GitHub Actions (`.github/workflows/gmail_watch.yml`) and can be turned on or off from the **Gmail** tab on the website (owner password) or from the Actions page. Setup steps are in [DEPLOY.md](docs/DEPLOY.md).

## Guides
- [Git guide for the team](docs/GIT_GUIDE.md)
- [Deploy to Streamlit Community Cloud](docs/DEPLOY.md)
- [Presentation slides content](docs/SLIDES.md)

Licensed under the [MIT License](LICENSE).

> ⚠️ Student demo project. It gives a helpful warning, not a guarantee. Always verify with the official company.
