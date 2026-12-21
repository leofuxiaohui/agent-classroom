"""The site's top bar folds away (seo._bar): a chevron hides it, a Menu tab brings it back, and the choice is kept in
localStorage so the next page opens folded too. UAT row 848 (scripts/uat/bar_fold.py) checks it in a browser."""

import seo


def test_the_bar_has_a_fold_chevron_and_a_tab_to_bring_it_back():
    bar = seo._bar("tools")
    assert '<button class="bl-fold" type="button" aria-label="Hide the top bar"' in bar
    assert '<button class="bl-unfold" type="button" aria-label="Show the top bar"' in bar
    assert bar.index("bl-fold") < bar.index("</header>") < bar.index("bl-unfold")  # the tab stays when the bar hides
    assert seo.FOLD_JS in bar and 'localStorage.getItem(k)==="1"' in seo.FOLD_JS


def test_folded_hides_the_bars_row_but_keeps_a_posts_progress_line():
    assert ".bl-folded .bl-bar .bl-top { display: none; }" in seo.CSS
    assert ".bl-folded .bl-unfold { display: inline-flex; }" in seo.CSS
    assert ".bl-folded .vz-prog" not in seo.CSS


def test_on_a_phone_the_chevron_keeps_a_44px_tap():
    assert ".bl-fold::after { content: \"\"; position: absolute; left: -6px; right: -6px; top: 50%; height: 44px;" in seo.CSS
