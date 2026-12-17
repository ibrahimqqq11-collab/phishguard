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
| **Message Agent** | threats, urgency, requests for password / OTP / card number / ID photo, fake prizes, money or gift-card requests, "I changed my number" impersonation, fake job fees, prompt-injection attempts | keyword rules (Arabic + English) averaged with a Gemini score |
| **URL Agent** | IP instead of a domain, URL shorteners, suspicious TLDs (.xyz, .top…), words like *login / verify*, look-alike brand domains (`paypa1.com`, `vodafone-gift.com`) | pure Python, links are **never opened** |
| **Sender Agent** | a sender that claims to be a company but doesn't match (bank from a normal mobile number, company from `@gmail.com`, look-alike email domains) | pure Python + `brands.json` |
| **Decision Agent** | combines the 3 scores with fixed weights → level | 0–39 Safe · 40–69 Suspicious · 70–100 High Risk |

**Scoring details**
- Weights: message 35%, links 40%, sender 25%. If an agent is skipped (no links, or no sender given) its weight is shared between the others, e.g. no links → message 58%, sender 42%.
- Safety floors: if any single agent scores ≥ 85 the result is at least *High Risk* (70); if any agent scores ≥ 40 the result is at least *Suspicious* (40). This stops one strong warning from being averaged away.
- The LLM never changes the score. It only writes the explanation and advice.
- Without a Gemini key (or if Gemini fails / hits the free-tier limit) everything still works using the rules only.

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
streamlit run app.py
```

Get a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
The app also runs without a key (rules only).

**Run the tests:**

```bash
python -m pytest -q tests                        # unit tests
python tests/evaluate.py                         # 40-message test set
python tests/evaluate.py tests/holdout_set.json  # 20 unseen messages
```

The tests also run automatically on GitHub Actions for every push and pull request.

## Project structure

```
app.py            Streamlit website (RTL Arabic UI: check / history / stats / about tabs, report download)
graph.py          LangGraph pipeline (3 agents in parallel → decision)
agents.py         the 4 agents + Gemini helper
tools.py          rule-based checks: keywords, URLs, sender, masking
brands.json       18 Egyptian & global brands with their official domains
database.py       SQLite history (sensitive numbers masked)
samples/          6 demo messages (2 safe, 2 suspicious, 2 high risk)
tests/            unit tests, 40-message test set, 20-message holdout set, evaluate.py, results
docs/             screenshot, team Git guide, deployment guide, slides
.github/          GitHub Actions workflow that runs the tests
```

## Results

Rules only (no Gemini):

| Test set | Accuracy | Scams caught | Safe messages wrongly flagged |
|---|---|---|---|
| Main set (40 messages, 20 scam + 20 safe) | **100%** | 20/20 | 0 |
| Holdout set (20 new messages, written after the rules were finished) | **85%** | 7/10 | 0 |

The rules were improved using the main set, so the **holdout set is the honest number**.
The 3 missed holdout messages (a "mum, send me a recharge card" story, a fake investment offer, a fake "bank fraud team" asking for the code) show where rules alone are weak and Gemini helps.
See [`tests/results_rules_only.txt`](tests/results_rules_only.txt) and [`tests/results_holdout.txt`](tests/results_holdout.txt).

## Guides
- [Git guide for the team](docs/GIT_GUIDE.md)
- [Deploy to Streamlit Community Cloud](docs/DEPLOY.md)
- [Presentation slides content](docs/SLIDES.md)

Licensed under the [MIT License](LICENSE).

> ⚠️ Student demo project. It gives a helpful warning, not a guarantee. Always verify with the official company.
