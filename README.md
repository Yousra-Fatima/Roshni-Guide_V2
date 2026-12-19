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

## Notes & Disclaimers
- Educational decision-support prototype; not an official K-Electric bill calculator or certified engineering design.
- AI narration (if configured via `OPENAI_API_KEY`) is strictly optional and only explains deterministic local outputs.
- All tariff and quote figures carry source dates and confidence/staleness badges.
