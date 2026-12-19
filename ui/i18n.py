"""English and Roman Urdu text for the whole app (no CSS, no logic).

Rules:
* UI text lives in UI (key -> (English, Roman Urdu)).
* Engine messages (decision_rules, bill_reconciliation) stay in English in the engine
  and are translated at display time via MESSAGES and PATTERNS. tests/test_i18n.py
  fails if an engine message has no Roman Urdu version, so edits cannot silently
  fall back to English.
* Roman Urdu here was drafted by an AI. Have a native speaker review it.
"""
from __future__ import annotations

import re
from typing import Any

ENGLISH = "English"
ROMAN_URDU = "Roman Urdu"
LANGUAGES = (ENGLISH, ROMAN_URDU)


def is_ur(language: str | None) -> bool:
    return language == ROMAN_URDU


# ---------------------------------------------------------------- UI strings
UI: dict[str, tuple[str, str]] = {
    "brand_subtitle": ("Household solar & backup decision support", "Ghar ke liye solar aur backup ki rehnumai"),
    "step_of": ("STEP {i} OF {n}", "QADAM {i} / {n}"),
    "min_left": ("about {m} min left", "takreeban {m} minute baqi"),
    "question": ("QUESTION", "SAWAL"),
    "optional": ("OPTIONAL", "IKHTIYARI"),
    "back": ("Back", "Wapas"),
    "cancel": ("Cancel", "Mansookh"),
    "skip": ("Skip", "Chhor dein"),
    "continue": ("Continue", "Aage barhein"),
    "see_reco": ("See my recommendation", "Mera mashwara dekhein"),
    "update_reco": ("Update my recommendation", "Mashwara update karein"),
    "privacy_note": (
        "A few quick questions · You can go back and change any answer",
        "Chand mukhtasar sawal · Aap wapas ja kar koi bhi jawab badal sakte hain",
    ),
    "units_needed": (
        "Please enter the units from your bill to continue.",
        "Aage barhne ke liye apne bill ke units likhein.",
    ),
    "type_number": ("Type a number", "Number likhein"),
    "units_unsure": ("I do not know my units", "Mujhe apne units nahin pata"),
    "lbl_units_range": ("Roughly how many units a month?", "Takreeban mahina kitne units?"),
    "range_under_200": ("Under 200 units", "200 se kam units"),
    "range_200_400": ("200 to 400 units", "200 se 400 units"),
    "range_400_700": ("400 to 700 units", "400 se 700 units"),
    "range_over_700": ("Over 700 units", "700 se ziyada units"),
    "fb_units_range": ("We will use about {u} units a month for now.", "Abhi hum takreeban {u} units mahina istemal karenge."),
    "units_range_needed": ("Please choose a range to continue.", "Aage barhne ke liye koi range chunein."),
    "units_range_answer": ("About {u} units (chosen from a range)", "Takreeban {u} units (range se chuna gaya)"),
    "we_assume": ("we assume {n}", "hum {n} farz karte hain"),
    "fb_backup": ("Together these draw roughly {kw} kW while running.", "Yeh sab milkar chalte waqt takreeban {kw} kW lete hain."),
    "none_chosen": ("None chosen", "Koi nahin chuna"),
    "k_save": ("WHERE YOU CAN SAVE", "KAHAN BACHAT HO SAKTI HAI"),
    "tip_stats": (
        "Typical use: about {u} units a month. Could save roughly {s} units a month.",
        "Aam istemal: takreeban {u} units mahina. Takreeban {s} units mahina bachaye ja sakte hain.",
    ),
    "save_total": (
        "Following these tips could save roughly {s} units a month.",
        "In tareeqon par amal se takreeban {s} units mahina bachaye ja sakte hain.",
    ),
    "save_total_pkr": (
        "Following these tips could save roughly {s} units a month, about PKR {p} on your bill.",
        "In tareeqon par amal se takreeban {s} units mahina bachaye ja sakte hain, yaani bill mein takreeban PKR {p}.",
    ),
    "note_appliances": (
        "Appliance figures are typical ballpark values, not measurements from your home.",
        "Appliances ke figures aam andaze hain, aap ke ghar ki paimaish nahin.",
    ),
    # option labels
    "ke_yes": ("Yes, K-Electric", "Haan, K-Electric"),
    "ke_no": ("No, another utility", "Nahin, koi aur company"),
    "cat_home": ("Home / Apartment", "Ghar / Apartment"),
    "cat_shop": ("Shop / Office (Commercial)", "Dukaan / Daftar (Commercial)"),
    "cat_factory": ("Factory / Warehouse (Industrial)", "Factory / Godown (Industrial)"),
    "roof_yes": ("Yes: my own or approved roof, no shade", "Haan: apni ya manzoor shuda chhat, saya nahin"),
    "roof_no": ("No: rented, shaded, or no permission", "Nahin: kirayay ki, saaye wali, ya ijazat nahin"),
    "prof_night": ("Mostly in the evening and at night", "Zyadatar sham aur raat ko"),
    "prof_mixed": ("A mix of daytime and evening", "Din aur sham dono mein"),
    "prof_day": ("Mostly during the day", "Zyadatar din mein"),
    # control labels
    "lbl_provider": ("Provider", "Company"),
    "lbl_category": ("Connection type", "Connection ki qisam"),
    "lbl_language": ("Language", "Zabaan"),
    "lbl_roof": ("Roof", "Chhat"),
    "lbl_units": ("Units used last month", "Pichle mahine ke units"),
    "lbl_outage": ("Longest power cut (hours)", "Sab se lambi load shedding (ghantay)"),
    "lbl_load": ("Sanctioned load (from your bill)", "Sanctioned load (bill se)"),
    "load_1": ("1 kW or less (lifeline possible)", "1 kW ya kam (lifeline mumkin)"),
    "load_n": ("{k} kW", "{k} kW"),
    "load_other": ("More than 5 kW (type it)", "5 kW se ziyada (likhein)"),
    "load_unknown": ("I don't know (we will use 2 kW)", "Mujhe nahin pata (hum 2 kW lenge)"),
    "choose_one": ("Choose one option to continue.", "Aage barhne ke liye ek option chunein."),
    "lbl_prepaid": ("I have a prepaid meter", "Mere paas prepaid meter hai"),
    "lbl_incremental": (
        "Units billed under the incremental consumption package (if any)",
        "Incremental consumption package mein bill huay units (agar hon)",
    ),
    "lbl_incremental_ph": ("Leave empty if none", "Na hon to khali chhor dein"),
    "note_adj_fca_only": (
        "Includes fuel adjustment of Rs {f} per unit ({fm}). The quarterly adjustment does not apply to you.",
        "Fuel adjustment Rs {f} fi unit ({fm}) shamil hai. Quarterly adjustment aap par laagu nahin.",
    ),
    "note_icp_adj": (
        "Units under the incremental package pay the fuel adjustment but not the quarterly adjustment.",
        "Incremental package ke units par fuel adjustment lagta hai, quarterly adjustment nahin.",
    ),
    "tou_yes": ("Yes, peak and off-peak are shown separately", "Haan, peak aur off-peak alag likhe hain"),
    "tou_no": ("No, one total for the month", "Nahin, mahine ka ek hi total hai"),
    "lbl_tou": ("ToU meter", "ToU meter"),
    "lbl_peak_units": ("Peak units", "Peak units"),
    "lbl_off_peak_units": ("Off-peak units", "Off-peak units"),
    "tou_needed": ("Type both numbers from your bill to continue.", "Aage barhne ke liye bill se dono numbers likhein."),
    "fb_tou_total": ("Total: {u} units this month.", "Kul: is mahine {u} units."),
    "tou_answer": ("{p} peak + {o} off-peak units", "{p} peak + {o} off-peak units"),
    "table_tou": ("time of use (peak/off-peak)", "time of use (peak/off-peak)"),
    "lbl_tariff": ("Tariff category (from your bill)", "Tariff category (bill se)"),
    "lbl_load_biz": ("Sanctioned load in kW (from your bill)", "Sanctioned load kW mein (bill se)"),
    "load_needed": ("Type the sanctioned load from your bill to continue.", "Aage barhne ke liye bill se sanctioned load likhein."),
    "tf_A2_small": ("A-2 Commercial, below 5 kW", "A-2 Commercial, 5 kW se kam"),
    "tf_A2_large": ("A-2 Commercial, 5 kW and above (peak/off-peak)", "A-2 Commercial, 5 kW ya ziyada (peak/off-peak)"),
    "tf_B-1": ("B-1 Industrial, small (400/230 V)", "B-1 Industrial, chhota (400/230 V)"),
    "tf_B-2": ("B-2 Industrial, up to 500 kW (400 V)", "B-2 Industrial, 500 kW tak (400 V)"),
    "tf_B-3": ("B-3 Industrial, 11 or 33 kV", "B-3 Industrial, 11 ya 33 kV"),
    "tf_B-4": ("B-4 Industrial, 66 or 132 kV", "B-4 Industrial, 66 ya 132 kV"),
    "tf_B-5": ("B-5 Industrial, 220 kV and above", "B-5 Industrial, 220 kV ya ziyada"),
    "m_bill": ("Estimated monthly bill", "Andazan mahana bill"),
    "note_business_source": (
        "Rates: NEPRA S.R.O. 279(I)/2026 (February 2026), tariff {code}.",
        "Rates: NEPRA S.R.O. 279(I)/2026 (February 2026), tariff {code}.",
    ),
    "lbl_load_other": ("Your sanctioned load (kW)", "Aap ka sanctioned load (kW)"),
    "fb_fixed": (
        "Fixed charge at this load: about Rs {f} a month (Rs {r} per kW).",
        "Is load par fixed charge: takreeban Rs {f} mahana (Rs {r} fi kW).",
    ),
    "lbl_protected": ("Yes, all of my last 6 bills were 200 units or less", "Haan, mere pichle 6 bills sab 200 units ya kam thay"),
    "lbl_night": ("Power cuts happen in the evening or at night", "Load shedding sham ya raat ko hoti hai"),
    "lbl_backup": (
        "I want key appliances to stay on during power cuts",
        "Load shedding mein zaroori appliances chalte rahein",
    ),
    "lbl_profile": ("Usage pattern", "Istemal ka andaaz"),
    "lbl_roof_area": ("Usable roof area (m²)", "Istemal ke qabil chhat ka raqba (m²)"),
    "lbl_bill": ("Latest monthly bill (PKR)", "Taaza mahana bill (PKR)"),
    "per_month_units": ("units / month", "units / mahina"),
    "per_day_hours": ("hours / day", "ghantay / din"),
    "sq_m": ("m²", "m²"),
    "pkr": ("PKR", "PKR"),
    # instant feedback
    "fb_units_day": ("That is about {d} units per day.", "Yeh takreeban {d} units rozana hain."),
    "fb_rough_bill": (
        "Rough bill at this usage: about PKR {b}. Your real bill may differ.",
        "Is istemal par andazan bill: takreeban PKR {b}. Aap ka asal bill mukhtalif ho sakta hai.",
    ),
    "fb_outage": (
        "That is about {p}% of the day without grid power.",
        "Yeh din ka takreeban {p}% hissa bijli ke baghair hai.",
    ),
    "fb_roof": (
        "Your roof could fit roughly {kw} kW of panels.",
        "Aap ki chhat par takreeban {kw} kW ke panels aa sakte hain.",
    ),
    # help
    "help_title": ("Where do I find this?", "Yeh kahan se milega?"),
    "help_units": (
        "Open your latest K-Electric bill and look for the units (kWh) used in the billing details. "
        "The wording can differ between bill formats. No bill handy? Make your best guess or ask the "
        "family member who pays it.",
        "Apna taaza K-Electric bill kholein aur billing tafseelat mein istemal shuda units (kWh) dekhein. "
        "Alfaz bill ke format ke mutabiq mukhtalif ho sakte hain. Bill paas nahin? Andaza lagayein ya jo "
        "bill bharta hai us se poochhein.",
    ),
    "help_bill": (
        "Use the total amount you paid or are asked to pay on your latest bill (PKR). This lets us check "
        "our estimate against your real bill.",
        "Apne taaza bill par likhi hui kul raqam (PKR) likhein jo aap ne ada ki ya jo ada karni hai. "
        "Is se hum apne andaze ko aap ke asal bill se mila sakte hain.",
    ),
    # results
    "result_tag": ("DECISION SUMMARY", "NATEEJA"),
    "stale": (
        "Answers changed since this result was calculated. Re-run to refresh recommendations.",
        "Is nateeje ke baad jawab badal gaye hain. Naya mashwara lene ke liye dobara chalayein.",
    ),
    "k_do_now": ("DO THIS NOW", "ABHI YEH KAREIN"),
    "k_why": ("WHY WE SUGGEST THIS", "HUM YEH KYUN KAHTE HAIN"),
    "k_change": ("WHAT COULD CHANGE THIS", "KYA BADALNE SE NATEEJA BADAL SAKTA HAI"),
    "k_verify": ("CHECK THESE NEXT", "AGLA QADAM: TASDEEQ KAREIN"),
    "double_check": ("Things to double check ({n})", "In baton ko dobara check karein ({n})"),
    "missing_prefix": ("Missing information: {names}", "Adhoori maloomat: {names}"),
    "recap": ("Plain language summary (optional)", "Aasaan zabaan mein khulasa (ikhtiyari)"),
    "edit_answers": ("Edit my answers", "Mere jawab tabdeel karein"),
    "edit": ("Edit", "Tabdeel"),
    "skipped": ("Skipped", "Chhor diya"),
    "yes": ("Yes", "Haan"),
    "no": ("No", "Nahin"),
    "hours": ("{h} hours", "{h} ghantay"),
    "units_word": ("{u} units", "{u} units"),
    "download": ("Download my action plan (.txt)", "Action plan download karein (.txt)"),
    "whatsapp": ("Share on WhatsApp", "WhatsApp par share karein"),
    "start_fresh": ("Start fresh", "Dobara shuru karein"),
    "m_daily": ("Daily use", "Rozana istemal"),
    "m_pv": ("Solar panel size", "Solar panel ka size"),
    "m_cost": ("Estimated cost", "Andazan laagat"),
    "u_units_day": ("units/day", "units/din"),
    "to": ("to", "se"),
    "kind_estimate": ("Estimate", "Andaza"),
    "kind_verified_quote": ("Verified quote", "Tasdeeq shuda quote"),
    "kind_missing_input": ("Not provided", "Maloomat nahin di"),
    "kind_stale_data": ("Outdated source", "Purana source"),
    "note_tariff": (
        "Tariff figures are sample assumptions until verified K-Electric data is loaded.",
        "Tariff ke figures sirf namoona hain jab tak tasdeeq shuda K-Electric data load nahin hota.",
    ),
    "note_tariff_source": (
        "Rates: NEPRA S.R.O. 279(I)/2026 (February 2026), using your {table} rates. TV fee is not included.",
        "Rates: NEPRA S.R.O. 279(I)/2026 (February 2026), aap ke {table} rates istemal huay. TV fee shamil nahin.",
    ),
    "table_lifeline": ("lifeline", "lifeline"),
    "table_protected": ("protected", "protected"),
    "table_unprotected": ("unprotected (general)", "unprotected (aam)"),
    "note_fixed": (
        "The bill estimate includes a fixed charge of Rs {total} a month: Rs {r} per kW x your {kw} kW sanctioned load. If your load is different, edit that answer.",
        "Bill ke andaze mein Rs {total} mahana fixed charge shamil hai: Rs {r} fi kW x aap ka {kw} kW sanctioned load. Agar load mukhtalif hai to woh jawab badlein.",
    ),
    "note_adj_in": (
        "Includes fuel adjustment of Rs {f} per unit ({fm}) and quarterly adjustment of Rs {q} per unit ({qp}).",
        "Fuel adjustment Rs {f} fi unit ({fm}) aur quarterly adjustment Rs {q} fi unit ({qp}) shamil hain.",
    ),
    "note_adj_partial": (
        "Includes {which} of Rs {v} per unit ({when}). {missing} is not included, so your real bill may be different.",
        "{which} Rs {v} fi unit ({when}) shamil hai. {missing} shamil nahin, is liye asal bill mukhtalif ho sakta hai.",
    ),
    "note_adj_out": (
        "Fuel and quarterly adjustments are not included, so your real bill is likely to be higher.",
        "Fuel aur quarterly adjustment shamil nahin, is liye asal bill shayad ziyada hoga.",
    ),
    "note_adj_exempt": (
        "Fuel and quarterly adjustments do not apply to lifeline consumers.",
        "Lifeline consumers par fuel aur quarterly adjustment laagu nahin hota.",
    ),
    "adj_fca": ("Fuel adjustment", "Fuel adjustment"),
    "adj_qtr": ("Quarterly adjustment", "Quarterly adjustment"),
    "note_prices": (
        "Equipment prices are an illustrative snapshot, not a supplier quote.",
        "Saman ki qeematein sirf misaal ke taur par hain, kisi supplier ka quote nahin.",
    ),
    # export and share
    "ex_title": ("KARACHI ROSHNI GUIDE: ACTION SUMMARY (ESTIMATE ONLY)", "KARACHI ROSHNI GUIDE: ACTION KHULASA (SIRF ANDAZA)"),
    "ex_pathway": ("Pathway", "Mashwara"),
    "ex_headline": ("Headline", "Khulasa"),
    "ex_confidence": ("Confidence", "Aitemaad"),
    "ex_do_now": ("1. DO NOW (EFFICIENCY & QUICK WINS)", "1. ABHI KAREIN (BACHAT AUR FAURI FAIDAY)"),
    "ex_verify": ("2. VERIFY NEXT (SITE, TARIFF & QUOTES)", "2. AGLA QADAM (SITE, TARIFF AUR QUOTES)"),
    "ex_tracked": ("Tracked figures:", "Aham figures:"),
    "ex_safety": ("3. SAFETY & DISCLAIMERS", "3. HIFAZAT AUR WAZAHAT"),
    "ex_disclaimer": (
        "Educational prototype only; not an official bill or certified design.",
        "Sirf taleemi prototype hai; sarkari bill ya manzoor shuda design nahin.",
    ),
    "ex_recap": (
        "OPTIONAL PLAIN-LANGUAGE RECAP (NON-AUTHORITATIVE)",
        "AASAAN ZABAAN MEIN KHULASA (IKHTIYARI, SARKARI NAHIN)",
    ),
    "share_title": ("My Roshni Guide result", "Mera Roshni Guide ka nateeja"),
    "share_foot": ("Estimate only. Try it yourself:", "Sirf andaza hai. Khud try karein:"),
    "share_foot_nolink": ("Estimate only (Karachi Roshni Guide).", "Sirf andaza hai (Karachi Roshni Guide)."),
    # WhatsApp share: choice between a short summary and the full report
    "share_choice": ("What do you want to share?", "Aap kya share karna chahte hain?"),
    "share_short": ("Short summary", "Mukhtasar khulasa"),
    "share_full": ("Full report", "Poori report"),
    "share_full_warn": (
        "The full report includes your bill and usage numbers. Only share it with people you trust.",
        "Poori report mein aap ke bill aur units ke numbers hain. Sirf bharosemand logon se share karein.",
    ),
    "share_trimmed": (
        "(Report shortened for WhatsApp. Download the .txt file for the full version.)",
        "(WhatsApp ke liye report chhoti ki gayi. Poori report ke liye .txt file download karein.)",
    ),
    "footer": (
        "<strong>A friendly reminder:</strong> Karachi Roshni Guide is an educational "
        "estimator, not a K-Electric service, official tariff notification, legal opinion "
        "or substitute for your actual bill. Tariffs, taxes, eligibility and solar "
        "settlement rules can change. Confirm important decisions with your utility "
        "and a qualified professional.",
        "<strong>Ek dostana yaad dehani:</strong> Karachi Roshni Guide sirf taleemi andaza lagane wala "
        "hai. Yeh K-Electric ki service, sarkari tariff notification, qanooni raaye ya aap ke asal bill "
        "ka mutabadil nahin. Tariff, tax, ahliyat aur solar settlement ke qawaid badal sakte hain. "
        "Ahem faislon se pehle apni utility aur kisi mahir se tasdeeq kar lein.",
    ),
}

QUESTIONS: dict[str, tuple[tuple[str, str], tuple[str, str]]] = {
    # qid: ((English title, English hint), (Roman Urdu title, Roman Urdu hint))
    "language": (
        ("Language / Zabaan", "Choose how you would like to read this guide. / Aap kis zabaan mein parhna chahte hain?"),
        ("Language / Zabaan", "Choose how you would like to read this guide. / Aap kis zabaan mein parhna chahte hain?"),
    ),
    "ke": (
        ("Who supplies your electricity?", "This tells us whether K-Electric rates apply to you."),
        ("Aap ko bijli kaun si company deti hai?", "Is se pata chalta hai ke K-Electric ke rates aap par lagu hote hain ya nahin."),
    ),
    "category": (
        ("What type of connection is it?", "Pick the one that matches your bill."),
        ("Yeh kis qisam ka connection hai?", "Wohi chunein jo aap ke bill se milta ho."),
    ),
    "roof_suitable": (
        ("Can you put solar panels on your roof?", "Your own or approved roof, with no shade."),
        ("Kya aap apni chhat par solar panels laga sakte hain?", "Apni ya manzoor shuda chhat jis par saya na ho."),
    ),
    "monthly_units": (
        ("How many units did you use last month?", "Use the number from your latest bill."),
        ("Pichle mahine aap ne kitne units istemal kiye?", "Apne taaza bill ka number likhein."),
    ),
    "protected_history": (
        ("Were all of your last 6 monthly bills 200 units or less?", "K-Electric gives cheaper 'protected' rates to homes that stay at 200 units or less for 6 months in a row. Not sure? Your bill shows the units for past months. Only tick Yes if every one of the last 6 is 200 or less, because a wrong Yes makes the estimate much lower than your real bill."),
        ("Kya aap ke pichle 6 bills mein har mahine 200 units ya kam thay?", "K-Electric un gharon ko sasta 'protected' rate deta hai jo lagataar 6 mahine 200 units ya kam par rahein. Yaqeen nahin? Aap ke bill par pichle mahinon ke units likhe hote hain. Haan sirf tab chunein jab pichle 6 mahine sab 200 ya kam hon, warna andaza asal bill se bohat kam aayega."),
    ),
    "sanctioned_load_kw": (
        ("What is your sanctioned load?", "Printed on your K-Electric bill as 'Sanctioned Load' (kW). It sets your monthly fixed charge, and 1 kW or less can get lifeline rates. If you are not sure, choose 'I don't know'."),
        ("Aap ka sanctioned load kitna hai?", "Aap ke K-Electric bill par 'Sanctioned Load' (kW) likha hota hai. Is se mahana fixed charge banta hai, aur 1 kW ya kam par lifeline rate mil sakta hai. Agar yaqeen nahin to 'Mujhe nahin pata' chunein."),
    ),
    "business_tariff": (
        ("Which tariff category is on your bill?", "Look for 'Tariff' on your K-Electric bill, for example A-2 or B-2. It decides which rates apply."),
        ("Aap ke bill par kaun sa tariff likha hai?", "Apne K-Electric bill par 'Tariff' dekhein, maslan A-2 ya B-2. Is se rates tay hote hain."),
    ),
    "has_tou_meter": (
        ("Does your bill show peak and off-peak units separately?", "This means you have a ToU (time of use) meter. Peak hours are about 6 pm to 10:30 pm and cost more per unit."),
        ("Kya aap ke bill par peak aur off-peak units alag alag likhe hain?", "Iska matlab hai aap ke paas ToU (time of use) meter hai. Peak hours takreeban sham 6 se raat 10:30 tak hain aur in mein unit mehngi hoti hai."),
    ),
    "tou_units": (
        ("How many peak and off-peak units are on your latest bill?", "Copy both numbers from your bill. We use them instead of guessing when you use power."),
        ("Aap ke taaza bill par kitne peak aur off-peak units hain?", "Dono numbers bill se likhein. Hum andaza lagane ke bajaye yehi istemal karte hain."),
    ),
    "outage_hours": (
        ("How long is your longest power cut on a bad day?", "Think of the worst day, in hours."),
        ("Kharab din par sab se lambi load shedding kitni der ki hoti hai?", "Sab se mushkil din ke baare mein sochein, ghanton mein."),
    ),
    "night_outage": (
        ("Do power cuts happen in the evening or at night?", "Solar panels make no power at night, so this affects whether you need a battery."),
        ("Kya load shedding sham ya raat ko hoti hai?", "Solar panels raat ko bijli nahin banate, is liye battery ki zaroorat par asar padta hai."),
    ),
    "wants_backup": (
        ("Do you want key appliances to stay on during power cuts?", "This separates saving on your bill from keeping the lights on."),
        ("Kya aap chahte hain ke load shedding mein zaroori appliances chalte rahein?", "Is se bill ki bachat aur bijli jaari rakhne ki zaroorat alag hoti hai."),
    ),
    "backup_appliances": (
        ("Which appliances must keep running during a power cut?", "We assume typical numbers, for example 3 fans and 6 LED lights. The more you pick, the bigger (and costlier) a battery needs to be."),
        ("Load shedding mein kaun se appliances chalte rehne chahiye?", "Hum aam tadad farz karte hain, maslan 3 pankhe aur 6 LED lights. Jitne ziyada chunenge, battery utni bari (aur mehngi) hogi."),
    ),
    "main_appliances": (
        ("Which of these do you use a lot at home?", "Optional. We will suggest specific ways to save on each one you pick."),
        ("In mein se kaun se aap ghar mein ziyada istemal karte hain?", "Ikhtiyari. Jo aap chunenge un mein se har ek par bachat ke khaas tareeqay batayenge."),
    ),
    "load_profile": (
        ("When do you use most of your electricity?", "Optional. Daytime use matches solar panels best."),
        ("Aap zyada bijli kab istemal karte hain?", "Ikhtiyari. Din ka istemal solar panels ke liye sab se behtar hai."),
    ),
    "roof_area_m2": (
        ("How much roof space can you use?", "Optional. Roughly, in square metres. This limits the panel size."),
        ("Aap ki kitni chhat istemal ho sakti hai?", "Ikhtiyari. Takreeban, square metre mein. Is se panel ka size mehdood hota hai."),
    ),
    "actual_monthly_bill_pkr": (
        ("What was your latest monthly bill (PKR)?", "Optional. We use it to check our estimate against your real bill."),
        ("Aap ka taaza mahana bill kitna tha (PKR)?", "Ikhtiyari. Hum is se apna andaza aap ke asal bill se milate hain."),
    ),
}

PATHWAYS: dict[str, tuple[str, str]] = {
    "Efficiency First": ("Save energy first", "Pehle bijli bachayein"),
    "Solar Assessment": ("Check rooftop solar", "Chhat par solar check karein"),
    "Solar + Battery Review": ("Check solar with battery", "Battery ke saath solar check karein"),
    "Business Bill Check": ("Business bill check", "Karobari bill ka jaiza"),
    "Energy Management (Future Scope)": ("Business connections: coming later", "Karobari connections: baad mein"),
}
CONFIDENCE: dict[str, tuple[str, str]] = {
    "Indicative": ("Rough estimate", "Mota andaza"),
    "Low (Missing Inputs)": ("Low confidence: missing information", "Kam bharosa: maloomat adhoori"),
    "Low (Bill Gap)": ("Low confidence: bill does not match", "Kam bharosa: bill mel nahin khata"),
    "Low (Rough Units)": ("Low confidence: rough units", "Kam bharosa: units ka mota andaza"),
    "Low (Scope Boundary)": ("Low confidence: outside this guide", "Kam bharosa: is guide se bahar"),
}
MISSING_NAMES: dict[str, tuple[str, str]] = {
    "sanctioned load": ("sanctioned load", "sanctioned load"),
    "tariff category": ("tariff category", "tariff category"),
    "peak and off-peak units": ("peak and off-peak units", "peak aur off-peak units"),
    "monthly units": ("monthly units", "mahana units"),
    "roof suitability": ("roof suitability", "chhat ki sooratehal"),
}

# ------------------------------------------------- engine message translations
MESSAGES: dict[str, str] = {
    "Business connections are coming later; this guide is for homes right now":
        "Karobari connections baad mein shaamil honge; abhi yeh guide sirf gharon ke liye hai",
    "This guide covers homes only for now. Shops, offices and factories are billed differently (demand and power factor charges).":
        "Abhi yeh guide sirf gharon ke liye hai. Dukaan, daftar aur factory ka bill mukhtalif tareeqay se banta hai (demand aur power factor charges).",
    "Choose Home / Apartment to get a household recommendation.":
        "Ghar ka mashwara lene ke liye Ghar / Apartment chunein.",
    "Do not use home sizing or home unit rates for a shop, office or factory connection.":
        "Dukaan, daftar ya factory ke connection ke liye ghar ka size ya ghar ke rates istemal na karein.",
    "Note when your business uses the most power and ask a qualified engineer for an energy audit.":
        "Dekhein ke aap ka karobar sab se zyada bijli kab istemal karta hai aur kisi mahir engineer se energy audit karwayein.",
    "Official tariff schedule, your meter's peak demand and power factor readings, and a licensed contractor's quote.":
        "Sarkari tariff schedule, aap ke meter ki peak demand aur power factor readings, aur licence yafta contractor ka quote.",
    "Check which appliances use the most power: ACs, fridges, geysers and anything left on standby. Review fan and light timings.":
        "Dekhein kaun se appliances sab se zyada bijli istemal karte hain: AC, fridge, geyser aur standby par chhoda hua saman. Pankhon aur lights ke auqaat bhi dekhein.",
    "Watch your monthly units for 6 months, especially if you are close to 200 units (the protected limit).":
        "6 mahine tak apne mahana units dekhte rahein, khaas tor par agar aap 200 units (protected hadd) ke qareeb hain.",
    "Confirm current K-Electric rates, your roof condition and shading with a site visit.":
        "Mojooda K-Electric rates, chhat ki halat aur saye ki tasdeeq site visit se karein.",
    "Non-KE utility: the rates used here are K-Electric's, so check them with your own provider.":
        "Non-KE utility: yahan K-Electric ke rates istemal hue hain, is liye apni company se tasdeeq kar lein.",
    "Bill comparison skipped: verified tariff rates are not loaded yet, so your bill was not checked.":
        "Bill ka muazna nahin hua: tasdeeq shuda tariff rates abhi load nahin hain, is liye aap ka bill check nahin kiya ja saka.",
    "Start by saving energy: rooftop solar is not a good fit right now":
        "Pehle bijli bachayein: abhi chhat par solar munasib nahin",
    "Your roof is not available, approved or unshaded enough for a standard rooftop solar plan.":
        "Aap ki chhat standard solar plan ke liye dastiyab, manzoor shuda ya saye se paak nahin.",
    "Written permission and an unshaded roof area would let us check solar for you.":
        "Likhi hui ijazat aur saye se paak chhat ho to hum aap ke liye solar check kar sakte hain.",
    "If power cuts continue, ask an electrician about a small battery backup that suits your building.":
        "Agar load shedding jaari rahe to kisi electrician se apni imarat ke liye chhote battery backup ke baare mein poochhein.",
    "Saving energy comes first: solar is optional at your current usage":
        "Pehle bijli bachayein: aap ke mojooda istemal par solar ikhtiyari hai",
    "Your usage is low to moderate and you do not need backup, so solar would take a long time to pay for itself.":
        "Aap ka istemal kam se darmiyana hai aur backup ki zaroorat nahin, is liye solar ko apni laagat wapas karne mein bohat waqt lagega.",
    "Higher usage, or adding big cooling or daytime loads, could make solar worth checking.":
        "Zyada istemal, ya bade cooling ya din ke loads shaamil karne se solar check karna faidemand ho sakta hai.",
    "Check solar with battery backup": "Battery backup ke saath solar check karein",
    "Your roof looks usable and you need power during evenings, nights or long cuts.":
        "Aap ki chhat istemal ke qabil lagti hai aur aap ko sham, raat ya lambi load shedding mein bijli chahiye.",
    "Solar panels alone make no power at night.":
        "Sirf solar panels raat ko bijli nahin banate.",
    "If you do not need night backup, a simpler solar only setup (no battery) could work.":
        "Agar raat ka backup nahin chahiye to battery ke baghair sada solar setup kaafi ho sakta hai.",
    "Standard solar inverters shut down during outages unless they are designed for backup.":
        "Aam solar inverters load shedding mein band ho jaate hain jab tak woh backup ke liye na banaye gaye hon.",
    "How much power your must-have appliances need, usable battery size, and at least 3 itemized quotes.":
        "Aap ke zaroori appliances ko kitni bijli chahiye, battery ka istemal ke qabil size, aur kam az kam 3 tafseeli quotes.",
    "Check if rooftop solar suits your home": "Dekhein ke chhat par solar aap ke ghar ke liye munasib hai ya nahin",
    "Your roof looks suitable and cutting your bill is your main goal.":
        "Aap ki chhat munasib lagti hai aur bill kam karna aap ka bunyadi maqsad hai.",
    "If you often have night time power cuts, a battery would also need to be considered.":
        "Agar raat ko aksar load shedding hoti hai to battery ke baare mein bhi sochna hoga.",
    "Solar panels without a battery do not keep your power on during a cut.":
        "Battery ke baghair solar panels load shedding mein bijli jaari nahin rakhte.",
    "Current rules for connecting to the grid and being paid for extra power, and 3 comparable installer quotes.":
        "Grid se judne aur ziyada bijli ki adaigi ke mojooda qawaid, aur installers ke 3 muqabil quotes.",
    "Your monthly units are a rough estimate from the range you picked, so treat the sizing as preliminary.":
        "Aap ke mahana units aap ki chuni hui range ka mota andaza hain, is liye size ko abhi ibtidai samjhein.",
    "Find the units on your latest bill and update your answer for a firmer result.":
        "Apne taaza bill se units dekh kar jawab update karein taake nateeja zyada pukhta ho.",
    "Bill comparison skipped because your units are a rough estimate.":
        "Bill ka muazna nahin hua kyunke aap ke units sirf mota andaza hain.",
    "Battery size uses a typical guess for must-have appliances because none were chosen.":
        "Battery ka size zaroori appliances ke aam andaze par hai kyunke koi appliance nahin chuna gaya.",
    "Running an AC on battery needs a much larger and costlier system. Backing up only the essentials is usually more affordable.":
        "AC ko battery par chalane ke liye bohat bara aur mehnga system chahiye. Sirf zaroori cheezon ka backup aam tor par sasta parta hai.",
    # bill reconciliation
    "The modelled bill diverges materially from your actual bill. Check fixed charges, taxes, surcharges, peak hour rates and your unit history before relying on savings or payback estimates.":
        "Hamara andazan bill aap ke asal bill se kaafi mukhtalif hai. Savings ya payback ke andaze par bharosa karne se pehle fixed charges, taxes, surcharges, peak hour rates aur apni units ki history check karein.",
    "The modelled bill is within the accepted tolerance of your actual bill.":
        "Hamara andazan bill aap ke asal bill ke qareeb hai.",
}

# Shops, factories and the sanctioned load answer.
MESSAGES.update({
    "Prepaid meters have their own NEPRA rate schedule, which this guide does not have yet, so standard rates were used. The quarterly adjustment is left out, as it does not apply to prepaid meters.":
        "Prepaid meters ka NEPRA ka alag rate schedule hai jo is guide mein abhi nahin, is liye aam rates istemal huay. Quarterly adjustment shamil nahin kiya gaya kyunke prepaid meters par laagu nahin hota.",
    "Your sanctioned load was not known, so 2 kW was assumed. Check the load on your bill, because it changes the fixed charge.":
        "Aap ka sanctioned load maloom nahin tha, is liye 2 kW farz kiya gaya. Apne bill par load check karein, kyunke is se fixed charge badalta hai.",
    "Your estimated K-Electric bill and where you can save":
        "Aap ka andazan K-Electric bill aur bachat ke tareeqe",
    "Your tariff has one rate all day, so using fewer units is what lowers the bill.":
        "Aap ke tariff mein saara din ek hi rate hai, is liye kam units istemal karna hi bill kam karta hai.",
    "Switch off machines, ACs and lights when not in use, and service motors and compressors.":
        "Istemal na ho to machines, AC aur lights band karein, aur motors aur compressors ki servicing karwayein.",
    "Fixed charges here use your full sanctioned load. Real bills use your highest demand reading (MDI), so your actual fixed charge may be lower.":
        "Yahan fixed charges poore sanctioned load par lagaye gaye hain. Asal bill sab se ziyada demand (MDI) par banta hai, is liye asal fixed charge kam ho sakta hai.",
    "Power factor penalties are not included in this estimate.":
        "Is andaze mein power factor penalty shamil nahin.",
    "Fuel and quarterly adjustments and power factor penalties are not included in this estimate.":
        "Is andaze mein fuel aur quarterly adjustment aur power factor penalty shamil nahin.",
    "Businesses that work in the daytime can use most solar power directly, which pays back faster.":
        "Jo karobar din mein kaam karte hain woh zyada tar solar bijli seedha istemal kar sakte hain, is liye paisa jaldi wapas aata hai.",
    "Your meter's highest demand reading (MDI) and power factor, and at least 3 itemized quotes before buying solar.":
        "Apne meter ki sab se ziyada demand (MDI) aur power factor, aur solar khareedne se pehle kam az kam 3 tafseeli quotes.",
})

# Messages with numbers or names inside. (regex, Roman Urdu template using {0}, {1}, ...)
PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"^(.+) units are charged at the incremental package rate of PKR (.+) per unit\.$"),
        "{0} units incremental package ke rate PKR {1} fi unit par lagaye gaye.",
    ),
    (
        re.compile(r"^Your connection falls under tariff (.+)\.$"),
        "Aap ka connection tariff {0} mein aata hai.",
    ),
    (
        re.compile(r"^Estimated monthly bill: about PKR (.+), including PKR (.+) fixed charges\.$"),
        "Andazan mahana bill: takreeban PKR {0}, jis mein PKR {1} fixed charges hain.",
    ),
    (
        re.compile(
            r"^Peak hours cost PKR (.+) more per unit\. Moving half of your peak-hour use to other "
            r"hours could save about PKR (.+) a month\.$"
        ),
        "Peak hours mein har unit PKR {0} mehngi hai. Peak ka aadha istemal doosre ghanton mein le jaane se "
        "takreeban PKR {1} mahana bach sakte hain.",
    ),
    (
        re.compile(r"^Panel size capped to (.+) kW to fit your roof \(the estimate was (.+) kW\)\.$"),
        "Panel ka size {0} kW tak mehdood kiya gaya taake aap ki chhat mein aa sake (andaza {1} kW tha).",
    ),
    (
        re.compile(
            r"^You used about (.+) units, close to the (.+) unit protected threshold\. A few extra units "
            r"can change how your bill is treated, so check the rule against your bill history\.$"
        ),
        "Aap ne takreeban {0} units istemal kiye, jo {1} unit ki protected hadd ke qareeb hai. Chand units "
        "ziyada hone se bill ka tareeqa badal sakta hai, is liye qaida apne bill ki history se check karein.",
    ),
    (
        re.compile(r"^Try to stay under (.+) units: look at ACs, fridges and fans first\.$"),
        "{0} units se neeche rehne ki koshish karein: pehle AC, fridge aur pankhe dekhein.",
    ),
    (
        re.compile(r"^Missing inputs \((.+)\): treat sizing as preliminary\.$"),
        "Adhoori maloomat ({0}): size ko abhi ibtidai samjhein.",
    ),
]


# ----------------------------------------------------------------- helpers
def t(key: str, language: str | None = ENGLISH, **fmt: Any) -> str:
    en, ur = UI[key]
    text = ur if is_ur(language) else en
    return text.format(**fmt) if fmt else text


def question_text(qid: str, language: str | None) -> tuple[str, str]:
    en, ur = QUESTIONS[qid]
    return ur if is_ur(language) else en


def _pick(table: dict[str, tuple[str, str]], key: str, language: str | None) -> str:
    pair = table.get(key)
    if pair is None:
        return key
    return pair[1] if is_ur(language) else pair[0]


def pathway_label(pathway: str, language: str | None) -> str:
    return _pick(PATHWAYS, pathway, language)


def confidence_label(confidence: str, language: str | None) -> str:
    return _pick(CONFIDENCE, confidence, language)


def missing_name(name: str, language: str | None) -> str:
    return _pick(MISSING_NAMES, name, language)


def _translate_pattern(text: str) -> str | None:
    for regex, template in PATTERNS:
        match = regex.match(text)
        if match:
            groups = list(match.groups())
            if template.startswith("Adhoori maloomat"):
                groups[0] = ", ".join(missing_name(g.strip(), ROMAN_URDU) for g in groups[0].split(","))
            return template.format(*groups)
    return None


def has_translation(text: str) -> bool:
    return text in MESSAGES or any(regex.match(text) for regex, _ in PATTERNS)


def tm(text: str, language: str | None) -> str:
    """Translate an engine message for display. Unknown text falls back to English."""
    if not is_ur(language):
        return text
    if text in MESSAGES:
        return MESSAGES[text]
    return _translate_pattern(text) or text


def format_answer(qid: str, value: Any, language: str | None, *, units_range: str | None = None) -> str:
    """Short human readable version of an answer for the 'Edit my answers' list."""
    if qid in ("roof_area_m2", "actual_monthly_bill_pkr") and not value:
        return t("skipped", language)
    if qid == "ke":
        return t("ke_yes" if value else "ke_no", language)
    if qid == "category":
        key = {"Home / Apartment": "cat_home", "Shop / Office (Commercial)": "cat_shop"}.get(value, "cat_factory")
        return t(key, language)
    if qid == "language":
        return str(value)
    if qid == "roof_suitable":
        return t("roof_yes" if value else "roof_no", language)
    if qid == "monthly_units":
        if not value:
            return t("skipped", language)
        if units_range:
            return t("units_range_answer", language, u=f"{int(value):,}")
        return t("units_word", language, u=f"{int(value):,}")
    if qid in ("backup_appliances", "main_appliances"):
        ids = list(value or [])
        if not ids:
            return t("none_chosen" if qid == "backup_appliances" else "skipped", language)
        return ", ".join(appliance_name(i, language) for i in ids)
    if qid == "sanctioned_load_kw":
        return f"{float(value or 0):g} kW" if value else t("skipped", language)
    if qid == "has_tou_meter":
        return t("skipped", language) if value is None else t("yes" if value else "no", language)
    if qid == "business_tariff":
        return t(f"tf_{value}", language) if value else t("skipped", language)
    if qid == "outage_hours":
        return t("hours", language, h=int(value or 0))
    if qid in ("night_outage", "wants_backup", "protected_history"):
        return t("yes" if value else "no", language)
    if qid == "load_profile":
        return profile_label(str(value), language)
    if qid == "roof_area_m2":
        return f"{float(value):,.0f} m²"
    if qid == "actual_monthly_bill_pkr":
        return f"PKR {float(value):,.0f}"
    return str(value)


def profile_label(profile: str, language: str | None) -> str:
    key = {
        "Mostly evening and night use": "prof_night",
        "Mixed daytime and evening use": "prof_mixed",
        "Mostly daytime use": "prof_day",
    }.get(profile)
    return t(key, language) if key else profile


# ------------------------------------------------------------- appliances
# id: (English name, Roman Urdu name, English tip, Roman Urdu tip). Tips are empty for backup only items.
APPLIANCES: dict[str, tuple[str, str, str, str]] = {
    "ac": (
        "Air conditioner (AC)", "Air conditioner (AC)",
        "Set it to 26°C or higher, use the timer, keep doors closed and clean the filter every month. An inverter AC uses far less when you next replace it.",
        "Isay 26°C ya us se ooper rakhein, timer istemal karein, darwaze band rakhein aur har mahine filter saaf karein. Agli baar badalte waqt inverter AC kaafi kam bijli istemal karta hai.",
    ),
    "fridge": (
        "Refrigerator / freezer", "Fridge / freezer",
        "Keep it away from walls and heat, check that the door seals tightly, let hot food cool before storing it, and defrost it regularly if it is not frost free.",
        "Isay deewar aur garmi se door rakhein, darwaze ki rubber check karein, garam khana thanda kar ke rakhein, aur agar frost free nahin to baqaidgi se defrost karein.",
    ),
    "fans": (
        "Ceiling fans", "Chhat ke pankhe",
        "Switch fans off in empty rooms. When you replace an old fan, a DC (BLDC) fan uses far less power.",
        "Khali kamron mein pankhe band rakhein. Purana pankha badalte waqt DC (BLDC) pankha bohat kam bijli istemal karta hai.",
    ),
    "geyser": (
        "Water heater (geyser)", "Paani garam karne wala geyser",
        "Use a timer, switch it off once the water is hot, lower the thermostat and insulate the pipes.",
        "Timer lagayein, paani garam hote hi band kar dein, thermostat kam rakhein aur pipes par insulation karwayein.",
    ),
    "pump": (
        "Water pump / motor", "Paani ki motor / pump",
        "Run it only to fill the tank, fit a float switch if you can, and fix leaks so it does not run extra.",
        "Sirf tanki bharne ke liye chalayein, ho sake to float switch lagayein, aur leaks theek karwayein taake extra na chale.",
    ),
    "washing_machine": (
        "Washing machine", "Washing machine",
        "Wash full loads and use short or cold cycles for lightly dirty clothes.",
        "Poora load dhoyein aur halke ganday kapron ke liye chhota ya thanda cycle istemal karein.",
    ),
    "iron": (
        "Iron", "Istri",
        "Iron all clothes in one batch instead of a few at a time.",
        "Kapron ko thore thore karne ke bajaye aik hi dafa mein istri karein.",
    ),
    "lights_old": (
        "Older bulbs and tubes", "Purane bulb aur tube lights",
        "Replace them with LED bulbs, which give the same light for a fraction of the power.",
        "Inhein LED bulbs se badal dein, jo usi roshni ke liye bohat kam bijli lete hain.",
    ),
    "ups": (
        "UPS or inverter", "UPS ya inverter",
        "Switch it off when not needed, and replace old batteries, as weak ones waste power while charging.",
        "Zaroorat na ho to band rakhein, aur purani batteries badal dein kyunke kamzor batteries charge hote waqt bijli zaaya karti hain.",
    ),
    "lights_led": ("LED lights", "LED lights", "", ""),
    "router": ("Wi-Fi router", "Wi-Fi router", "", ""),
    "tv": ("TV or computer", "TV ya computer", "", ""),
}


def appliance_name(appliance_id: str, language: str | None) -> str:
    en, ur, _, _ = APPLIANCES[appliance_id]
    return ur if is_ur(language) else en


def appliance_tip(appliance_id: str, language: str | None) -> str:
    _, _, en, ur = APPLIANCES[appliance_id]
    return ur if is_ur(language) else en


def appliance_label(appliance_id: str, quantity: int, language: str | None) -> str:
    """Checkbox label. Shows the assumed count when it is more than one."""
    name = appliance_name(appliance_id, language)
    return f"{name} ({t('we_assume', language, n=quantity)})" if quantity > 1 else name
