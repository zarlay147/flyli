from flyli import ui
from flyli.models import Verification
from flyli import combine
from helpers import leg, request


def make_combo(**kw):
    o = leg("aller", (2027, 1, 27), (10, 5), (12, 55), 300, number="AT 761")
    i = leg("retour", (2027, 2, 3), (14, 20), (18, 50), 280, "Transavia", number="TO 3071")
    c = combine.build_combos([o], [i], request(**kw))[0]
    c.labels = ["Meilleur compromis"]
    c.explanation = combine.explain(c, c)
    return c


def test_proposal_card_content():
    c = make_combo()
    c.verification = Verification("confirmé", other_price=575.0, gap=-5.0)
    h = ui.proposal_html(1, c)
    assert "1 · Meilleur compromis" in h
    assert "575 €" in h                       # le prix le plus bas des deux sources
    assert "mer. 27 janv." in h and "10h05 → 12h55" in h and "AT 761" in h
    assert "Réserver l'aller" in h
    assert "Prix confirmé" in h and "royalairmaroc.com" in h and "transavia.com" in h
    assert 'target="_blank"' in h


def test_badges():
    c = make_combo()
    c.verification = Verification("écart", other_price=640.0, gap=60.0)
    assert "Écart de 60 €" in ui.badge_html(c)
    c.verification = Verification("non vérifié", note="Crédit gratuit épuisé.")
    assert "Non vérifié — Crédit gratuit épuisé." in ui.badge_html(c)
    c.verification = None
    assert "Non vérifié" in ui.badge_html(c)


def test_untrusted_text_is_escaped():
    c = make_combo()
    c.outbound.airline = '<script>alert(1)</script>'
    c.outbound.booking_url = "javascript:alert(1)"
    h = ui.proposal_html(1, c)
    assert "<script>" not in h and "&lt;script&gt;" in h
    assert "javascript:" not in h              # lien non https remplacé par Google Flights


def test_chips_and_advice():
    h = ui.chips_html(request(checked_bags_per_pax=1), "Casablanca")
    assert "Orly → Casablanca" in h and "2 adultes · 1 enfant" in h and "1 bagage soute" in h
    assert "± 3 j" in h and "7 jours ± 2" in h
    a = ui.advice_html("Prenez : <bas>", "Pars mardi")
    assert "Le conseil" in a and "&lt;bas&gt;" in a


def test_sky_has_animation():
    h = ui.sky_html("Décollage")
    assert "fl-plane" in h and "fl-bob" in h and "fl-trail" in h and h.count("fl-cloud") == 3
    assert "@media (prefers-reduced-motion: reduce)" in ui.STYLE
