# 🛡️ PhishGuard

**A simple multi-agent phishing & scam message detector for Arabic (including Egyptian dialect) and English.**

Paste an SMS, WhatsApp message or email (or upload a screenshot) and four AI agents analyze it.
You get a risk level (Safe / Suspicious / High Risk), a score from 0 to 100, the main reasons, and advice in simple Egyptian Arabic.

> 🔗 **Live demo:** https://YOUR-APP-NAME.streamlit.app  *(replace after deployment)*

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
| **Message Agent** | threats, urgency, requests for password / OTP / card number, fake prizes, money requests, prompt-injection attempts | keyword rules (Arabic + English) averaged with a Gemini score |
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

**Run the test set** (40 messages, 20 scam + 20 safe):

```bash
python tests/evaluate.py
```

## Project structure

```
app.py            Streamlit website (RTL Arabic UI, history, "try example")
graph.py          LangGraph pipeline (3 agents in parallel → decision)
agents.py         the 4 agents + Gemini helper
tools.py          rule-based checks: keywords, URLs, sender, masking
brands.json       18 Egyptian & global brands with their official domains
database.py       SQLite history (sensitive numbers masked)
samples/          6 demo messages (2 safe, 2 suspicious, 2 high risk)
tests/            40-message test set + evaluate.py + results
docs/             screenshot, team Git guide, deployment guide
```

## Results (preliminary)

On our 40-message test set (rules only, no Gemini): **90% accuracy**, 16/20 scams caught, **0** safe messages wrongly flagged.
See [`tests/results_rules_only.txt`](tests/results_rules_only.txt). This is a small test set, so treat it as a first estimate.

## Team

| Name | Role |
|---|---|
| _Member 1_ | Team lead / Decision Agent |
| _Member 2_ | Message Agent |
| _Member 3_ | URL Agent |
| _Member 4_ | Sender Agent |
| _Member 5_ | LangGraph pipeline |
| _Member 6_ | Streamlit UI |
| _Member 7_ | Testing & evaluation |
| _Member 8_ | Report & presentation |

## Guides
- [Git guide for the team](docs/GIT_GUIDE.md)
- [Deploy to Streamlit Community Cloud](docs/DEPLOY.md)
- [Presentation slides content](docs/SLIDES.md)

> ⚠️ Student demo project. It gives a helpful warning, not a guarantee. Always verify with the official company.
