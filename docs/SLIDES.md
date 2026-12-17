# PhishGuard: presentation slides content (12 slides)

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
- 🔍 **Message Agent:** scam words, OTP/password requests, threats, prizes, prompt injection
- 🔗 **URL Agent:** IP links, shorteners, .xyz/.top, fake brand domains (never opens links)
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
- Links checked without opening them
- Card and account numbers masked before saving (`****1234`)
- API key in `.env` / Streamlit Secrets, never in the code

## Slide 9: Live demo
1. Open the website (live link)
2. Click **"جرّب مثال"** → fake bank message → **"حلّل"** → 🔴 High Risk
3. Open the agent details: fake NBE domain, mobile-number sender
4. Try a safe message (friend / real Amazon order) → 🟢 Safe
5. Paste a message from the audience
6. Show the History and Stats tabs, and download the report

## Slide 10: Results
- Main set: 40 messages (20 scam, 20 safe, Arabic + English) → **100%** (first version: 90%)
- We added rules for "I changed my number", fake job fees, ID-photo and gift-card requests
- Holdout set: 20 **new** messages written after the rules were done → **85%** (7/10 scams, 10/10 safe)
- **0 safe messages wrongly flagged** in both sets (all numbers: rules only, without Gemini)
- Still missed by rules: fake investments, "send me a recharge card" stories, fake "fraud team" asking for the code

## Slide 11: Limitations & future work
- **Limitations:** keyword rules can be avoided · small brand list (18) · links not expanded · free-tier AI limits · small test set
- **Future:** real dataset · WhatsApp/Telegram bot · safe link expansion + blocklists · learned weights · browser extension · user feedback button

## Slide 12: Thank you
- Thank you! Questions?
- 🔗 GitHub: github.com/ibrahimqqq11-collab/phishguard
- 🌐 Live demo: phishguard-eg.streamlit.app
- Team names
