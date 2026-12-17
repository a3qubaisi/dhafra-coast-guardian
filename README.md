# Dhafra Coast Guardian · حارس ساحل الظفرة

**Tatweer Hackathon Edition 2 · Track 1: Environment**
Team Lafy: Abdulla Alqubaisi, Eissa Alqubaisi, Reem Alqubaisi

**▶️ Demo video:** [docs/demo.mp4](docs/demo.mp4) — under 3 minutes: the problem, a real run of the working app on a phone (same code as deployed), proof from testers, and the plan.

**📎 Submission files:** [Pitch deck (8 slides)](docs/pitch-deck.pdf) · [Demo video](docs/demo.mp4) · [Existing solutions](docs/existing-solutions.md) · [Evidence from testers](docs/evidence.md) · [AI tools used](docs/ai-tools.md)


Anyone on a beach, island, mangrove or campsite in Al Dhafra can report waste, an oil
sheen or harmed wildlife in seconds on WhatsApp, in Arabic or English, by photo, voice
note or text. AI classifies the report and rates how urgent it is, it appears on a
public live map, and volunteers who opted in get an alert so clean-up starts the same day.

## What we protect and what threatens it

- **Protecting:** Al Dhafra's coastline, islands, mangroves, marine reserves and desert campsites.
- **Threats:** litter left by visitors and campers, oil and chemical sheens, and harm to
  turtles, birds, dugongs and other wildlife that is seen but reported late or not at all.
- **Evidence the harm goes down:** each report is tracked from *open* to *cleaned*, with
  time to clean-up and before/after photos (see `docs/evidence.md`).

## How it works

1. Send a photo, voice note or message to the WhatsApp number.
2. AI (or keyword rules offline) labels it: waste, oil, wildlife or other, severity 1–3,
   with a one-line summary in English and Arabic.
3. The bot asks for the location (📎 > Location).
4. The report appears on the live map; volunteers who sent **JOIN** get an alert with a map link.
5. Responders mark it *in progress*, *cleaned* or *dismissed* on the map using a responder token.

WhatsApp commands: `JOIN` / `انضمام` (volunteer), `STOP` / `إيقاف` (leave), `HELP` / `مساعدة`.

## Privacy

- Reporters' phone numbers are stored only as salted hashes and never shown on the map or API.
- Only volunteers who send JOIN have their number stored, so they can receive alerts; STOP deletes it.
- The bot asks people not to photograph faces. Photos are reviewed before any public demo.
- Data is collected only with consent; names are removed before submission.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # optional: add keys
uvicorn app.main:app --reload
```

Open http://localhost:8000 for the map. Run the tests with `pytest`.

## Connect Telegram (free, recommended for testing)

1. In Telegram, message **@BotFather**, send `/newbot`, and pick a name and username.
2. Copy the token BotFather gives you into the app's `TELEGRAM_BOT_TOKEN` setting.
3. Make sure `PUBLIC_BASE_URL` is set. On startup the app connects the bot to
   `https://<your-app>/telegram` automatically, with a secret header so only Telegram can call it.

The same commands and AI work on Telegram and WhatsApp.

## Connect WhatsApp (Twilio)

1. Create a free Twilio account → Messaging → Try it out → *Send a WhatsApp message*.
2. Join the sandbox from your phone with the code Twilio shows.
3. Set *When a message comes in* to `https://<your-app>/whatsapp` (POST).
4. Add `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `PUBLIC_BASE_URL` to the app's settings.

## Deploy (Render)

Push this repo to GitHub, then on Render choose *New → Blueprint* and select the repo;
`render.yaml` does the rest. Add your keys under *Environment*. On the free plan the
database resets when the app restarts, so add a Render disk (or export reports) before
collecting real evidence.

## Built with

Python, FastAPI, SQLite, Leaflet + OpenStreetMap, Twilio WhatsApp API, OpenAI
(vision + speech-to-text). AI tools used during the hackathon are listed in `docs/ai-tools.md`.

## License

MIT, open source as required by the Tatweer Hackathon.
