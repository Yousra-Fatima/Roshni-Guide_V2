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
Skip buttons on optional questions, a units check with a "Where do I find this?" help box, instant feedback under inputs (units per day, share of the day without power, roof capacity), time left in the progress bar, results ordered as do now, why, what could change, check next, an "Edit my answers" panel that jumps to one answer and back, cost shown as a range, and a WhatsApp share button with a choice of short summary or full report (set `APP_URL` to include your app link; see "Adding your app link" below). Warnings sit in "Things to double check", which opens automatically when confidence is low.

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

## Adding your app link (APP_URL) for WhatsApp sharing

The WhatsApp message ends with "Try it yourself: <link>". The link comes from `APP_URL`.
If it is not set, the message still works, just with no link.

**On Streamlit Community Cloud (live app)**
1. Open share.streamlit.io, find your app, click the three dots, then **Settings**, then **Secrets**.
2. Paste this line (use your real address from the browser bar):
   `APP_URL = "https://your-app-name.streamlit.app"`
3. Click **Save**. The app restarts by itself in about a minute.

**On your own computer**
- Either create `.streamlit/secrets.toml` with the same line, or put `APP_URL=https://...` in `.env`.
- Both files are git ignored, so they never go to GitHub.

The app checks the environment variable first, then Streamlit secrets.

## Monthly update: fuel and quarterly adjustments

Bills include a fuel charges adjustment (FCA) and a quarterly adjustment, both in Rs per unit.
They change often, so the team updates them in `commercial/tariff_data.json`, block `"adjustments"`:

```json
"fca_pkr_per_kwh": 1.25,          // from the latest NEPRA decision or a current KE bill
"fca_month": "November 2026",
"fca_source": "NEPRA decision ... / KE bill",
"quarterly_pkr_per_kwh": -0.40,   // negative = refund
"quarterly_period": "Oct-Dec 2026",
"quarterly_source": "NEPRA decision ..."
```

- Leave a value as `null` if you do not have it. The app then tells users it is not included.
- `exempt_tables` lists groups that do not pay these (default: `lifeline`). Check each decision.
- Both are added per unit, before electricity duty and GST, for homes, shops and factories.
- After editing, run `pytest` and redeploy.

## NEPRA sources used (checked 19-20 Dec 2026)

| What | Source | Value in app |
|---|---|---|
| Base rates (homes, shops, factories) | S.R.O. 279(I)/2026, Annex-C (12 Feb 2026) | `tariff_data.json` slabs, A-2, B-1..B-5 |
| Fuel adjustment | S.R.O. 2353(I)/2026 (8 Dec 2026), para 33 | Rs 2.86/unit, Dec 2026 to Feb 2027 bills, also KE |
| Quarterly adjustment | S.R.O. 2356(I)/2026 (9 Dec 2026), paras 2-3 | Rs 1.1948/unit, same months; not lifeline, prepaid or package units |
| Incremental package (factories) | S.R.O. 2100(I)/2026 (12 Nov 2026), para 5.6 | Rs 25.30/unit from Nov 2026 bills (provisional); positive FCA only |

Not yet in the app: prepaid rate schedule (Annex-A-1), MDI-based fixed charges, power factor penalties, TV fee.
Next update due: March 2027 bills (new FCA and quarterly decisions).
