"""Papercuts the whole-site sweep found outside the lessons, on a phone (UAT row 696, scripts/uat/site_sweep.py
--part pages checks them in a browser).

Each was seen on the site: taps under 44 points beside another target (the blog's Share pill and Start the free
course, Help desk's views and Practice again, Review's steps, the certificate's fold, the RAG simulator's chunk
numbers), Context Chef's footer under its bottom bar, and words under 4.5 to 1 (the Agent page's run outline,
Monitor's handed-to-a-person key, the certificate's name placeholder).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(*parts: str) -> str:
    return (ROOT / Path(*parts)).read_text(encoding="utf-8")


CSS = read("web", "style.css")
TOUCH = CSS.split("/* ---- touch screens: everything you tap is at least 44 by 44 points ---- */", 1)[1].split("\n}", 1)[0]


def lum(hex_: str) -> float:
    c = [int(hex_.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def ratio(a: str, b: str) -> float:
    la, lb = lum(a), lum(b)
    return (max(la, lb) + .05) / (min(la, lb) + .05)


def test_the_blogs_share_pill_and_start_button_take_a_thumb():
    # The pill stays 30 points by the author's link and gets a 44-point tap; the hub's button by the logo was 40.
    seo = read("seo.py")
    assert re.search(r"@media \(pointer: coarse\) \{ \.bl-sh \{ position: relative; \} \.bl-sh::after \{ content: \"\"; "
                     r"position: absolute; inset: 50% 0 auto; height: 44px; transform: translateY\(-50%\); \} \}", seo)
    assert "  .bl-btn { min-height: 44px; padding: 0 16px; font-size: 15px; }" in seo
    assert ".bl-btn { min-height: 40px" not in seo


def test_a_lane_figures_arrows_stay_their_own_size_on_a_phone():
    # The lane turns into one column and each arrow turns to point down: a full-width arrow turned on its end stood
    # 300 points tall over the boxes above and below (start_return in MCP vs Skills vs Plugins).
    assert ".vz-lane > span { transform: rotate(90deg); line-height: 1; justify-self: center; } }" in read("seo.py")


def test_help_desk_review_and_the_certificate_take_a_thumb():
    assert ".tm-btn, .hd-views button, .rv-st { min-height: 44px; }" in TOUCH
    folds = re.search(r"\.ls-peek > summary[^{]*\{ padding-block: 12px; \}", TOUCH)
    assert folds and ".tm-how summary" in folds.group(0) and ".ct-post > summary" in folds.group(0)


def test_the_rag_simulators_chunk_numbers_take_a_thumb():
    # The note says "Tap one to read it": its numbers were 19 points, 3 apart, over Show all 21 articles.
    rag = read("web", "tools", "rag.css")
    block = rag.split("@media (pointer: coarse) {\n  #artsNote .slots", 1)[1].split("\n}", 1)[0]
    assert "#artsNote button.slot { position: relative; min-width: 30px; height: 30px;" in block
    # an ::after is placed from inside the border (1.5 each side): 27 + 9 + 9 = 45 tall
    assert '#artsNote button.slot::after { content: ""; position: absolute; inset: -9px -3px; }' in block
    assert "gap: 6px" in block  # 1.5 points past each border on both sides: two taps never overlap
    assert "@media (pointer: coarse) { .legend > .tg { min-height: 44px; } }" in rag  # the map's topic toggles were 26


def test_context_chefs_footer_clears_its_bottom_bar():
    chef = read("web", "tools", "chef.css")
    phone = chef.split("@media (max-width: 760px) {", 1)[1].split("\n}", 1)[0]
    assert "body:has(.ch-bar) { padding-bottom: 96px; }" in phone  # the footer is after main, so main's padding missed it
    assert ".ch-page:has(.ch-bar) { padding-bottom" not in chef


def test_the_agent_pages_outline_monitors_key_and_the_name_placeholder_read():
    units = read("web", "units.html")
    kicker = re.search(r"  \.un-next small \{[^}]*\}", units).group(0)
    assert "opacity" not in kicker  # EVERY UNIT DONE, white at 85% on the teal, was 4.15 to 1
    assert re.search(r"\.ag-empty ol \{[^}]*\}", CSS) and "opacity" not in re.search(r"\.ag-empty ol \{[^}]*\}", CSS).group(0)
    assert ".ag-empty li span {" in CSS and "background: #e5e7eb; color: #4b5563;" in CSS
    assert ratio("#4b5563", "#e5e7eb") >= 4.5
    assert ".mn-key .h { color: #b45309; } .mn-key .h b { color: #d97706; }" in CSS  # the dot keeps the chart's amber
    assert ratio("#b45309", "#ffffff") >= 4.5 and ratio("#d97706", "#ffffff") >= 3
    cert = read("web", "certificate.html")
    assert ".ct-paper .ct-name.empty { color: #7b8494;" in cert
    assert ratio("#7b8494", "#fffdf6") >= 3  # 1.8rem: big text


def test_ask_kais_second_line_is_full_white_on_the_teal():
    skins = read("web", "skins.css")
    rule = re.search(r":where\(\[data-skin\]\) \.kai-ask small \{[^}]*\}", skins).group(0)
    assert "opacity" not in rule  # "Your coach" at 85% white on the teal was 4.15 to 1
    assert ratio("#ffffff", "#0d7c6d") >= 4.5


def test_the_system_messages_label_and_a_tapped_code_button_read():
    assert ".mt-sys .ls-msg { background: #f1f5f9; color: #475569; }" in CSS
    assert ".mt-sys .ls-msg > span { opacity: 1; }" in CSS  # gray at 70% on gray was 2.58 to 1
    assert ratio("#475569", "#f1f5f9") >= 4.5
    assert ".cp-act:hover { background: color-mix(in srgb, var(--brand) 6%, var(--card)); }" in CSS
    mix = "#" + "".join(f"{round(.06 * int(a, 16) + .94 * int(b, 16)):02x}" for a, b in zip(("0d", "7c", "6d"), ("ff", "ff", "ff")))
    assert ratio("#0d7c6d", mix) >= 4.5  # the hover a tap leaves on a phone


def test_the_certificates_chips_the_quiet_tour_button_and_pennys_hello_x():
    import re as _re
    dark = read("workshop", "dark.py")
    assert "|chips)" in _re.search(r"KEEP = re\.compile\([^)]*\)[^)]*\)", dark, _re.S).group(0)  # 2.37 to 1 in Dark
    skins = read("web", "skins.css")
    assert ':where([data-skin]:not([data-skin="dark"])) .kai-ask.tour-quiet { background: var(--sheet); color: var(--brand); }' in skins
    assert ratio("#0d7c6d", "#ffffff") >= 4.5  # white on pale teal was 1.55 to 1
    assert ".cl-hello-x { min-width: 44px; min-height: 44px; }" in TOUCH
