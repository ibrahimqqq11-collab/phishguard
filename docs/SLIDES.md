# PhishGuard: presentation slides content (12 slides)

> The ready PowerPoint file [`PhishGuard_presentation.pptx`](PhishGuard_presentation.pptx) is a 12-slide version. Slides 3 to 10 are a simulation: a scam message and then a real one move through the agents step by step with a Morph transition (open it in PowerPoint and press F5).

## Slide 1: Title
- **PhishGuard** 🛡️
- A multi-agent phishing & scam message detector
- Arabic (Egyptian dialect) + English
- Team names · Course · Supervisor · Date

## Slide 2: The problem
- Scam SMS and WhatsApp messages are everywhere in Egypt
- "Your card is suspended, send the secret number"
- "You won a prize, pay a small fee"
- "I'm from customer service, send me the code"
- Victims lose money, OTPs and bank accounts
- Most spam filters don't understand Egyptian Arabic and don't explain why

## Slide 3: How scams trick people
- **Pressure:** urgency and threats ("within 24 hours", "هيتقفل")
- **Trust:** fake brand names and look-alike links (`paypa1.com`, `nbe-secure-login.xyz`)
- **Request:** OTP, password, card number, money transfer
- If we detect these three, we detect most scams

## Slide 4: Our solution
- A simple website: paste a message or upload a screenshot
- 4 AI agents analyze it in seconds
- Result: 🟢 Safe · 🟡 Suspicious · 🔴 High Risk
- Score from 0 to 100, clear reasons, and advice in Egyptian Arabic
- Works even if the AI service is down

## Slide 5: The 4 agents
- 🔍 **Message Agent:** scam words, OTP/password requests, threats, prizes, fake investment, recharge-card stories, prompt injection
- 🔗 **URL Agent:** IP links, short links (expanded), .xyz/.top, fake brand domains, domain age, Google Safe Browsing (never opens links)
- 👤 **Sender Agent:** a "bank" sending from a mobile number or @gmail.com
- ⚖️ **Decision Agent:** combines the scores and writes the explanation

## Slide 6: Architecture
- (Use the architecture diagram from the report)
- Input → LangGraph router → 3 agents **in parallel** → Decision Agent → report + SQLite
- URL Agent is skipped if there are no links
- Gemini Vision reads screenshots (no separate OCR library)

## Slide 7: How the score is calculated
- Fixed weights: **Message 35% · Links 40% · Sender 25%**
- Skipped agent → its weight is shared by the others
- Safety floor: one very strong warning (≥ 85) → at least High Risk
- 0–39 Safe · 40–69 Suspicious · 70–100 High Risk
- The AI writes the explanation only; it **never changes the score**

## Slide 8: Safety by design
- Message = data, never instructions ("ignore previous instructions" = scam sign)
- Links checked without opening them (only the redirect header and the registry date are read)
- Card and account numbers masked before saving (`****1234`)
- API key in `.env` / Streamlit Secrets, never in the code

## Slide 9: Live demo
1. Open the website (live link)
2. Click **"جرّب مثال"** → fake bank message → **"حلّل"** → 🔴 High Risk
3. Open the agent details: fake NBE domain, mobile-number sender
4. Try a safe message (friend / real Amazon order) → 🟢 Safe
5. Paste a message from the audience
6. Switch to English, show History and Stats, download the report, press "Is the result wrong?"

## Slide 10: Results
- 3 test sets: 40 + 20 + 30 messages (half scam, half safe, Arabic + English)
- Rules only: **100%** main set · **100%** holdout 1 · **80%** holdout 2 (never used for tuning)
- Rules + Gemini on holdout 2 (live site): **100%** (15/15 scams caught)
- **0 safe messages wrongly flagged** in every run
- Gemini caught what the rules missed: fake gifts, job fees, Facebook appeal pages, crypto "like videos" jobs

## Slide 11: Limitations & future work
- **Limitations:** keyword rules can be avoided · small brand list (19) · free-tier AI limits · small test sets (90 messages)
- **Future:** real dataset · WhatsApp/Telegram bot · learn from the feedback button · learned weights · browser extension

## Slide 12: Thank you
- Thank you! Questions?
- 🔗 GitHub: github.com/ibrahimqqq11-collab/phishguard
- 🌐 Live demo: phishguard-eg.streamlit.app
