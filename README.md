# Karachi Roshni Guide (3-Member Modular MVP)

A household-first electricity and solar decision-support Streamlit app for Karachi (K-Electric), refactored from the `Roshni-Guide-main` prototype and inspired by the architectural patterns (not verbatim code) of GreenInvest Pakistan.

## Team Ownership
- **Member 1 (Technical & Energy Logic):** `technical/`, `data/appliance_database.json`, `tests/test_technical.py`
- **Member 2 (Commercial & Data):** `commercial/`, `tests/test_financial.py`
- **Member 3 (UI/UX, AI Narration & App Integration):** `app.py`, `ui/`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`

## Quick Start
```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\Activate.ps1 on Windows
pip install -r requirements.txt
streamlit run app.py
```

## Languages (English and Roman Urdu)
Language is the first question and switches the whole app immediately. UI text and question text live in `ui/i18n.py`. Engine messages stay in English inside `technical/decision_rules.py` and are translated at display time. If you add or reword an engine message, add its Roman Urdu line to `MESSAGES` (or `PATTERNS` for messages containing numbers); `tests/test_i18n.py` fails until you do. The Roman Urdu was drafted by an AI, so have a native speaker review it.

## Usability features
Skip buttons on optional questions, a units check with a "Where do I find this?" help box, instant feedback under inputs (units per day, share of the day without power, roof capacity), time left in the progress bar, results ordered as do now, why, what could change, check next, an "Edit my answers" panel that jumps to one answer and back, cost shown as a range, and a WhatsApp share button (set `APP_URL` to include your app link). Warnings sit in "Things to double check", which opens automatically when confidence is low.

## Appliance advice and battery sizing
Two questions use `data/appliance_database.json` (typical ballpark values, NOT measurements; edit them as you gather better numbers):
1. "Which appliances must keep running during a power cut?" (asked only if backup is wanted) sizes the battery from those loads, with typical quantities (for example 3 fans). Without an answer the old 0.45 kW guess is used and a warning says so.
2. "Which of these do you use a lot?" (optional) gives specific saving tips, ranked by typical saving, scaled down so they never claim more than the user's real units. A PKR saving shows only once verified slabs are filled into `tariff_data.json`.
If someone does not know their units, they can pick a range (under 200, 200 to 400, 400 to 700, over 700). The app then uses the midpoint, labels the result "Low confidence: rough units", skips the protected threshold note and the bill check, and asks them to find the exact figure. Tip wording lives in `ui/i18n.py` (`APPLIANCES`); a test fails if an appliance has no tip in both languages.

## Optional inputs (asked last, never required)
Roof area (m²), usage pattern, and latest monthly bill (PKR). Roof area caps the solar size. The bill is compared with a modelled bill only when verified slabs are filled into `commercial/tariff_data.json` (`residential_slabs`, left empty on purpose). Otherwise the app says the check was skipped rather than guessing.

## Deploy on Streamlit Community Cloud
1. Push to GitHub. `.gitignore` already excludes `.env`, `.streamlit/secrets.toml` and `commercial/private/`.
2. Create the app with `app.py` as the entry file. Runtime needs only `requirements.txt`.
3. Optional AI recap: paste the keys from `.streamlit/secrets.example.toml` into App settings, Secrets. Without them the offline recap is used.
4. Keep real supplier quotes in `commercial/private/` (never committed). Tracked quote files must stay labelled "Illustrative".
5. Developers: `pip install -r requirements-dev.txt` then `pytest`.

## Notes & Disclaimers
- Educational decision-support prototype; not an official K-Electric bill calculator or certified engineering design.
- AI narration (if `OPENAI_API_KEY` is set; any OpenAI compatible provider such as Groq works via `OPENAI_BASE_URL` and `AI_MODEL`) is strictly optional and only explains deterministic local outputs.
- All tariff and quote figures carry source dates and confidence/staleness badges.
