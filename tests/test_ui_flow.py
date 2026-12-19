"""End to end checks of the wizard and results page using Streamlit's AppTest."""
import re
from pathlib import Path

import pytest

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)


def new_app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    return at


def page(at: AppTest) -> str:
    return " ".join(m.value for m in at.markdown)


def on_results(at: AppTest) -> bool:
    """True only on the results page. Do not search for 'result-card': the theme CSS contains it."""
    return 'class="roshni-card result-card"' in page(at)


def next_button(at: AppTest):
    return at.button(key="btn_next")


def advance(at: AppTest) -> None:
    next_button(at).click()
    at.run()
    assert not at.exception


def current_question(at: AppTest) -> str:
    found = re.search(r'question-number">([^<]+)</div>\s*<h1>([^<]+)</h1>', page(at))
    return found.group(2) if found else ""


def run_to_results(at: AppTest, units: int = 195, language: str = "English") -> AppTest:
    if language != "English":
        at.radio(key="q_lang").set_value(language).run()
    advance(at)                       # language
    advance(at)                       # provider
    advance(at)                       # category
    advance(at)                       # roof
    at.number_input(key="q_units").set_value(units).run()
    advance(at)                       # units
    advance(at)                       # outage
    advance(at)                       # night
    advance(at)                       # backup
    advance(at)                       # must keep running
    advance(at)                       # uses a lot (optional)
    advance(at)                       # usage pattern
    at.number_input(key="q_roof_area").set_value(12).run()
    advance(at)                       # roof area
    at.number_input(key="q_actual_bill").set_value(9000).run()
    advance(at)                       # bill -> results
    assert on_results(at)
    return at


def test_language_is_asked_first_and_switches_immediately():
    at = new_app()
    assert "Language / Zabaan" in page(at) and "QUESTION 01" in page(at)
    at.radio(key="q_lang").set_value("Roman Urdu").run()
    assert "SAWAL 01" in page(at)
    advance(at)
    assert "Aap ko bijli kaun si company deti hai?" in page(at)


def test_units_cannot_be_blank_and_help_is_available():
    at = new_app()
    for _ in range(4):
        advance(at)
    assert current_question(at) == "How many units did you use last month?"
    assert next_button(at).disabled is True
    assert "Please enter the units" in page(at)
    assert any("Where do I find this?" in e.label for e in at.expander)
    at.number_input(key="q_units").set_value(300).run()
    assert next_button(at).disabled is False
    assert "about 10.0 units per day" in page(at)


def test_optional_questions_have_skip_and_stay_skippable():
    at = new_app()
    at.number_input  # warm access
    for _ in range(4):
        advance(at)
    at.number_input(key="q_units").set_value(250).run()
    for _ in range(5):
        advance(at)                   # units, outage, night, backup, must keep running
    assert "OPTIONAL" in page(at)
    for _ in range(4):
        assert not at.button(key="btn_skip").disabled
        at.button(key="btn_skip").click()
        at.run()
        assert not at.exception
    assert on_results(at)
    assert at.session_state["quiz_answers"]["actual_monthly_bill_pkr"] is None


def test_progress_shows_time_left():
    assert "min left" in page(new_app())


def test_results_order_and_protected_warning_visible():
    at = run_to_results(new_app(), units=195)
    html = page(at)
    positions = [html.index(k) for k in ("DO THIS NOW", "WHY WE SUGGEST THIS", "CHECK THESE NEXT")]
    assert positions == sorted(positions)
    labels = [e.label for e in at.expander]
    assert any(label.startswith("Things to double check") for label in labels)
    assert "Edit my answers" in labels
    assert any("protected threshold" in m.value for m in at.markdown)


def test_cost_is_a_range():
    at = run_to_results(new_app(), units=600)
    values = [m.value for m in at.metric]
    assert any(" to " in v and "lakh" in v for v in values), values


def test_whatsapp_and_download_present_offline():
    at = run_to_results(new_app())
    links = [el for el in at.get("link_button")]
    assert links and "wa.me" in links[0].proto.url
    assert at.get("download_button")


def test_edit_answer_returns_straight_to_results():
    at = run_to_results(new_app(), units=195)
    at.button(key="edit_monthly_units").click()
    at.run()
    assert current_question(at) == "How many units did you use last month?"
    assert next_button(at).label == "Update my recommendation"
    at.number_input(key="q_units").set_value(600).run()
    advance(at)
    assert on_results(at)
    assert not any("protected threshold" in m.value for m in at.markdown)


def test_edit_cancel_keeps_result():
    at = run_to_results(new_app())
    at.button(key="edit_outage_hours").click()
    at.run()
    at.button(key="btn_back").click()
    at.run()
    assert on_results(at)


def test_roman_urdu_results_and_start_fresh_keeps_language():
    at = run_to_results(new_app(), units=195, language="Roman Urdu")
    html = page(at)
    assert "ABHI YEH KAREIN" in html and "NATEEJA" in html
    assert "protected hadd" in html or "protected" in html
    start = [b for b in at.button if b.label == "Dobara shuru karein"][0]
    start.click()
    at.run()
    assert "SAWAL 01" in page(at)
    assert at.session_state["quiz_answers"]["language"] == "Roman Urdu"


def test_commercial_path_is_short_and_translated():
    at = new_app()
    advance(at)                       # language
    advance(at)                       # provider
    at.radio(key="q_cat").set_value("Shop / Office (Commercial)").run()
    advance(at)
    assert on_results(at)
    assert "coming later" in page(at).lower()


# ---- bigger gains ------------------------------------------------------------
def skip_to_results(at: AppTest) -> AppTest:
    """Skip every remaining optional question (never touches the current answers)."""
    for _ in range(8):
        if on_results(at):
            break
        at.button(key="btn_skip").click()
        at.run()
        assert not at.exception
    assert on_results(at)
    return at


def to_units_step(at: AppTest) -> AppTest:
    for _ in range(4):
        advance(at)
    assert current_question(at) == "How many units did you use last month?"
    return at


def test_units_range_shortcut_needs_a_choice_and_lowers_confidence():
    at = to_units_step(new_app())
    at.checkbox(key="q_units_unsure").check().run()
    assert not at.exception
    assert next_button(at).disabled is True          # nothing chosen yet, nothing assumed
    assert "choose a range" in page(at)
    at.radio(key="q_units_range").set_value("200_400").run()
    assert next_button(at).disabled is False
    assert "about 300 units" in page(at)
    advance(at)                                       # units
    advance(at)                                       # outage
    advance(at)                                       # night
    advance(at)                                       # backup
    advance(at)                                       # must keep running
    skip_to_results(at)
    assert at.session_state["quiz_answers"]["units_range"] == "200_400"
    assert any(label.startswith("Things to double check") and e.proto.expanded
               for e in at.expander for label in [e.label])
    assert "Low confidence: rough units".upper() in page(at).upper()


def test_backup_appliance_step_only_when_backup_wanted():
    at = new_app()
    for _ in range(4):
        advance(at)
    at.number_input(key="q_units").set_value(300).run()
    advance(at)                       # units
    advance(at)                       # outage
    advance(at)                       # night
    at.checkbox(key="q_backup").uncheck().run()
    advance(at)                       # backup question -> next
    assert current_question(at) == "Which of these do you use a lot at home?"


def test_backup_step_shows_assumptions_and_live_load():
    at = new_app()
    for _ in range(4):
        advance(at)
    at.number_input(key="q_units").set_value(300).run()
    for _ in range(4):
        advance(at)                   # units, outage, night, backup
    assert current_question(at) == "Which appliances must keep running during a power cut?"
    assert "we assume 3" in at.checkbox(key="q_bk_fans").label
    assert "kW while running" in page(at)
    assert at.checkbox(key="q_bk_fridge").value is True
    assert at.checkbox(key="q_bk_ac").value is False
    base = at.session_state["quiz_answers"]["backup_appliances"]
    assert base is None               # nothing saved until Continue


def test_savings_tips_follow_the_appliances_you_pick():
    at = new_app()
    for _ in range(4):
        advance(at)
    at.number_input(key="q_units").set_value(500).run()
    for _ in range(5):
        advance(at)                   # through the must-keep-running step
    assert current_question(at) == "Which of these do you use a lot at home?"
    at.checkbox(key="q_main_ac").check().run()
    at.checkbox(key="q_main_geyser").check().run()
    advance(at)                       # keep the ticks: Continue, not Skip
    skip_to_results(at)
    html = page(at)
    assert "WHERE YOU CAN SAVE" in html
    assert "Air conditioner (AC)" in html and "Water heater (geyser)" in html
    assert any("typical ballpark values" in c.value for c in at.caption)
    assert html.index("WHERE YOU CAN SAVE") < html.index("DO THIS NOW")


def test_savings_tips_in_roman_urdu():
    at = new_app()
    at.radio(key="q_lang").set_value("Roman Urdu").run()
    for _ in range(4):
        advance(at)
    at.number_input(key="q_units").set_value(500).run()
    for _ in range(5):
        advance(at)
    at.checkbox(key="q_main_fridge").check().run()
    advance(at)
    skip_to_results(at)
    html = page(at)
    assert "KAHAN BACHAT HO SAKTI HAI" in html
    assert "Fridge / freezer" in html
    assert "units mahina" in html
