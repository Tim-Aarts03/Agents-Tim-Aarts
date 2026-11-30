import re

import pytest

from tools.site_build import (
    TEMPLATE,
    Colors,
    Contact,
    SiteConfig,
    cta_buttons,
    phone_link,
    mail_link,
    read_email,
    read_kvk,
    read_phone,
    render,
)

COLORS = Colors(primary="#111111", accent="#222222", background="#333333", text="#444444")
CONTACT = Contact(phone="06 12 34 56 78", kvk="12345678", email="test@example.com")


def test_phone_link_keeps_only_digits():
    assert phone_link("06 12 34 56 78") == "0612345678"
    assert phone_link("+31 6-1234 5678") == "+31612345678"


def test_read_phone_and_kvk():
    assert read_phone("- Telefoon: 06 12 34 56 78\n- E-mail: x") == "06 12 34 56 78"
    assert read_kvk({"invoice": {"kvk": "12345678"}}) == "12345678"
    with pytest.raises(ValueError):
        read_phone("- E-mail: x")
    with pytest.raises(ValueError):
        read_kvk({"invoice": {}})


def test_buttons_fall_back_to_calling_without_links():
    html = cta_buttons(SiteConfig(colors=COLORS), CONTACT.phone)
    assert "Bel voor een kennismaking" in html
    assert "tel:0612345678" in html


def test_buttons_use_form_and_booking_links():
    config = SiteConfig(form_url="https://forms.example/a", booking_url="https://cal.example/b", colors=COLORS)
    html = cta_buttons(config, CONTACT.phone)
    assert "Contactformulier invullen" in html
    assert "Kennismaking inplannen" in html
    assert "Bel voor" not in html


def test_real_template_renders_completely():
    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS), CONTACT)
    assert "{{" not in page
    assert "KvK 12345678" in page
    assert "#111111" in page


def test_site_never_names_client_or_prices():
    # Tim's rules: no client names and no prices on the site.
    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS), CONTACT).lower()
    assert "jacob" not in page
    assert "€" not in page


def test_only_tims_own_email_is_on_the_site():
    # Tim (2026-11-30): his own address is public so employers can mail; no other address may appear.
    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS), CONTACT)
    found = set(re.findall(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", page))
    assert found == {"test@example.com"}
    assert 'href="mailto:test@example.com?subject=Kennismaking%20T.A%20Vitality"' in page


def test_read_email_and_mail_link():
    assert read_email("- Telefoon: 06\n- E-mail: a.b@example.com\n") == "a.b@example.com"
    with pytest.raises(ValueError):
        read_email("- Telefoon: 06")
    assert mail_link("a@b.nl").startswith("mailto:a@b.nl?subject=")


def test_about_block_is_gone():
    # Tim (2026-11-30): "Wie ben ik" removed until he knows what he wants there.
    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS), CONTACT)
    assert "Wie ben ik" not in page and 'class="about"' not in page


def test_invalid_colour_is_rejected():
    bad = SiteConfig(colors=Colors(primary="green", accent="#222222", background="#333333", text="#444444"))
    with pytest.raises(ValueError):
        render(TEMPLATE.read_text(encoding="utf-8"), bad, CONTACT)


def test_photo_slots_are_empty_frames_in_concept_and_absent_live():
    template = TEMPLATE.read_text(encoding="utf-8")
    concept = render(template, SiteConfig(colors=COLORS, photo_placeholders=True), CONTACT)
    live = render(template, SiteConfig(colors=COLORS), CONTACT)
    assert concept.count("photo--empty") >= 3
    assert "photo--empty\"" not in live and 'data-slot="gains_1"' not in live


def test_filled_photo_slot_needs_alt_text():
    from tools.site_build import Photo, photo_html

    ok = SiteConfig(colors=COLORS, photos={"gains_1": Photo(src="a.jpg", alt="Collega's bewegen samen")})
    assert '<img src="photos/a.jpg" alt="Collega&#x27;s bewegen samen"' in photo_html("GAINS_1", ok)
    bad = SiteConfig(colors=COLORS, photos={"gains_1": Photo(src="a.jpg", alt="")})
    with pytest.raises(ValueError):
        photo_html("GAINS_1", bad)


def test_photo_crop_position_is_applied_and_validated():
    from tools.site_build import Photo, photo_html

    ok = SiteConfig(colors=COLORS, photos={"gains_1": Photo(src="a.jpg", alt="Sessie", position="50% 20%")})
    assert 'style="object-position: 50% 20%"' in photo_html("GAINS_1", ok)
    with pytest.raises(ValueError):
        Photo(src="a.jpg", alt="Sessie", position="top; background:url(x)")


def test_photo_credit_shows_in_footer_only_when_set():
    template = TEMPLATE.read_text(encoding="utf-8")
    with_credit = render(template, SiteConfig(colors=COLORS, photo_credit="A | B"), CONTACT)
    without = render(template, SiteConfig(colors=COLORS), CONTACT)
    assert "Foto's: A | B" in with_credit
    assert "Foto's:" not in without and "{{CREDIT_LINE}}" not in without


def test_countdown_target_is_ten_years_later_at_amsterdam_midnight():
    from datetime import date

    from tools.site_build import countdown_target

    assert countdown_target(date(2026, 11, 29), 10) == "2036-11-29T00:00:00+01:00"
    assert countdown_target(date(2026, 6, 1), 10) == "2036-06-01T00:00:00+02:00"  # summer time
    assert countdown_target(date(2028, 2, 29), 10) == "2038-02-28T00:00:00+01:00"


def test_countdown_only_rendered_when_configured():
    from datetime import date

    template = TEMPLATE.read_text(encoding="utf-8")
    on = render(template, SiteConfig(colors=COLORS, countdown_start=date(2026, 11, 29)), CONTACT)
    off = render(template, SiteConfig(colors=COLORS), CONTACT)
    assert 'data-end="2036-11-29T00:00:00+01:00"' in on
    assert 'class="countdown"' not in off


def test_steps_heading_is_hoe_het_werkt():
    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS), CONTACT)
    assert "Hoe het werkt" in page and "Meer is het niet" not in page


def test_band_page_is_gone():
    # Tim (2026-11-30): the "Werk is meer dan een salaris halen." page is removed for now.
    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS), CONTACT)
    assert "salaris" not in page and 'class="band"' not in page


def test_countdown_on_hero_and_contact():
    from datetime import date

    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS, countdown_start=date(2026, 11, 29)), CONTACT)
    assert page.count('class="countdown"') == 2
    contact = page[page.index('id="contact"'):]
    assert contact.index('class="countdown"') < contact.index("<footer")


def test_colour_variants_are_readable_and_derive_shades():
    import json

    from tools.site_build import VARIANTS, apply_variant, contrast, darken, mix

    assert darken("#A3302B") == "#8E2A25"
    assert mix("#000000", "#FFFFFF", 0.2) == "#CCCCCC"
    base = SiteConfig(colors=Colors(primary="#A3302B", accent="#1D1C1A", background="#F3EFE8", text="#1D1C1A"))
    for name, variant in json.loads(VARIANTS.read_text(encoding="utf-8")).items():
        cfg = apply_variant(base, variant)
        assert contrast(cfg.colors.primary, "#F3EFE8") >= 4.5, name
        page = render(TEMPLATE.read_text(encoding="utf-8"), cfg, CONTACT)
        assert "#A3302B" not in page.upper().replace("%23", "#"), name
    with pytest.raises(ValueError):
        apply_variant(base, {"primary": "#F0C000"})


def test_seo_tags_and_business_facts():
    import json as _json

    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS), CONTACT)
    assert "<title>Beweegsessies voor medewerkers in Haarlem | T.A Vitality</title>" in page
    assert '<meta property="og:title"' in page and '<meta name="description"' in page
    data = _json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))
    assert data["telephone"] == CONTACT.phone and data["areaServed"]["name"] == "Haarlem"
    # No domain yet: no canonical, og:url or url in the business data.
    assert "canonical" not in page and "og:url" not in page and "url" not in data


def test_seo_url_tags_and_sitemap_once_there_is_a_domain():
    from datetime import date

    from tools.site_build import robots_txt, sitemap_xml

    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS, site_url="https://example.nl"), CONTACT)
    assert '<link rel="canonical" href="https://example.nl/">' in page
    assert "Sitemap: https://example.nl/sitemap.xml" in robots_txt("https://example.nl/")
    assert "<loc>https://example.nl/</loc><lastmod>2026-11-30</lastmod>" in sitemap_xml("https://example.nl", date(2026, 11, 30))


def test_seo_texts_fit_in_google_results():
    with pytest.raises(ValueError):
        render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS, seo_title="x" * 61), CONTACT)
    with pytest.raises(ValueError):
        render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS, seo_description="x" * 161), CONTACT)


def test_step_four_is_uitvoering():
    page = render(TEMPLATE.read_text(encoding="utf-8"), SiteConfig(colors=COLORS), CONTACT)
    assert "<h3>Uitvoering</h3>" in page and "Op maat" not in page
