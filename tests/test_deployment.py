"""Streamlit Community Cloud readiness: secrets hygiene and no private quote leaks."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"gsk_[A-Za-z0-9]{20,}"),
    re.compile(r"""api[_-]?key\s*[=:]\s*["'][^"'\s]{12,}["']""", re.I),
]
TEXT_SUFFIXES = {".py", ".json", ".md", ".txt", ".toml", ".example", ".ini"}


def _repo_files():
    skip = {".git", "__pycache__", ".pytest_cache", ".venv", "venv"}
    for path in ROOT.rglob("*"):
        if path.is_file() and not (set(path.relative_to(ROOT).parts) & skip):
            yield path


def test_gitignore_blocks_secrets_and_private_quotes():
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for required in (".env", ".streamlit/secrets.toml", "commercial/private/*"):
        assert required in text


def test_no_real_secret_files_present():
    assert not (ROOT / ".env").exists()
    assert not (ROOT / ".streamlit" / "secrets.toml").exists()


def test_no_secret_looking_strings_in_tracked_text():
    hits = []
    for path in _repo_files():
        if path.suffix in TEXT_SUFFIXES or path.name.startswith(".env"):
            body = path.read_text(encoding="utf-8", errors="ignore")
            hits += [str(path.relative_to(ROOT)) for rx in SECRET_PATTERNS if rx.search(body)]
    assert not hits, f"possible secrets in: {hits}"


def test_private_quote_folder_is_empty_in_repo():
    extras = [p.name for p in (ROOT / "commercial" / "private").iterdir() if p.name != ".gitkeep"]
    assert not extras, f"private quotes found in tracked folder: {extras}"


def test_tracked_supplier_quotes_are_only_illustrative_samples():
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.load_workbook(ROOT / "commercial" / "supplier_quotes.xlsx", read_only=True)
    for ws in wb:
        rows = list(ws.iter_rows(values_only=True))
        header, body = rows[0], rows[1:]
        note_col = header.index("Source_Note")
        for row in body:
            assert str(row[note_col]).lower().startswith("illustrative"), (
                "Real supplier quotes belong in commercial/private/, which is git ignored."
            )


def test_runtime_requirements_are_lean_and_pytest_is_dev_only():
    runtime = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "streamlit" in runtime and "pytest" not in runtime
    assert "pytest" in (ROOT / "requirements-dev.txt").read_text(encoding="utf-8").lower()


def test_placeholder_sources_cannot_be_marked_verified():
    tariff = json.loads((ROOT / "commercial" / "tariff_data.json").read_text(encoding="utf-8"))
    prices = json.loads((ROOT / "commercial" / "equipment_prices.json").read_text(encoding="utf-8"))
    if "example.invalid" in tariff["source_url"]:
        assert tariff["is_sample_assumption"] is True
    if "sample" in prices["source_label"].lower():
        assert prices["is_verified_quote"] is False
