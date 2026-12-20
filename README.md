# Karachi Roshni Guide

A household-first electricity and solar decision-support Streamlit app for Karachi (K-Electric).
Bilingual (English / Roman Urdu), built on free tools only: GitHub, Streamlit Community Cloud and Groq.

## Quick start (Python 3.11+)
```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\Activate.ps1 on Windows
pip install -r requirements-dev.txt
streamlit run app.py
python -m pytest            # 50+ tests, ~2 seconds
```
Deploy: push to GitHub, then create the app on Streamlit Community Cloud pointing at `app.py`.

## Groq AI recap (optional, free)
1. Create a free key at https://console.groq.com/keys
2. Local: copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste the key.
   Streamlit Cloud: App settings -> Secrets -> add `GROQ_API_KEY = "..."`.
3. Without a key, or if Groq is down or rate-limited, the app shows a built-in recap and keeps working.

The model defaults to `openai/gpt-oss-120b` (`GROQ_MODEL` overrides it). The AI only rephrases figures
computed by the deterministic engine. Free-tier protection: replies are cached 6 h, all visitors share a
20 calls/minute cap, and one visitor can send at most 6 different answer sets.

## How the code is organised
```
app.py            entrypoint (routes between wizard and results; no logic)
core/             pure Python, no Streamlit: enums, message codes, question registry,
                  report builder, export text, paths
technical/        energy and sizing maths, the decision engine (decision_rules.py)
commercial/       tariffs, net billing, CAPEX, badges
i18n/             one catalog per language (en.py, ur.py): same keys in each
services/         Groq client + rate limiter
ui/               Streamlit only: theme.css, wizard, widgets, results, components
data/             editable JSON (tariffs, prices, appliances) + schemas/ that validate them
tests/            unit tests, data-schema tests, i18n parity, end-to-end AppTest walkthrough
```
Rules that keep it manageable:
- The engine never writes sentences or compares display text. It returns enums (`Pathway`, `Category`...)
  and message codes (`msg("warn.unusual_rate", rate=7)`). Wording lives only in `i18n/`.
- Questions are data (`core/questions.py`), not UI code.
- Data lives in `data/`; every file is validated against `data/schemas/` in CI.

See [CONTRIBUTING.md](CONTRIBUTING.md) for step-by-step recipes (add a question, a language, an appliance...).

## Notes & disclaimers
- Educational decision-support prototype; not an official K-Electric bill calculator or certified engineering design.
- Residential import rates come from NEPRA S.R.O. 279(I)/2026 (Annex-C), with protected, lifeline and fixed charges, plus fuel and quarterly adjustments, the additional surcharge, 1.5% electricity duty, 18% sales tax and the Rs 35 TV licence. The protected-tier bill model reproduces real KE bills to the paisa; unprotected and lifeline are not yet checked against a 2026 bill. Buyback rate, legacy credit and equipment prices are still **sample values** (flagged in the UI by badges). Replace them with sourced figures
  and dates before any public launch. Roman Urdu was drafted by an AI assistant: have a native speaker proofread
  `i18n/ur.py` (run `python scripts/export_translations.py > translations.csv` for a side-by-side sheet).
