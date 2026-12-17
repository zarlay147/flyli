from datetime import date

from flyli import combine, config
from flyli.dates import estimated_requests, inbound_dates, outbound_dates
from helpers import leg, request


def test_dates_window():
    req = request()
    outs = outbound_dates(req)
    assert outs[0] == date(2027, 1, 24) and outs[-1] == date(2027, 1, 30) and len(outs) == 7
    ins = inbound_dates(req)
    # séjour 5 à 9 jours : du 24+5 = 29 janv. au 30+9 = 8 févr.
    assert ins[0] == date(2027, 1, 29) and ins[-1] == date(2027, 2, 8)
    assert estimated_requests(req) == 7 + 11


def test_painful_hours():
    early = leg("aller", (2027, 1, 27), (6, 5), (8, 55), 100)
    late = leg("retour", (2027, 2, 3), (21, 0), (23, 40), 100)
    overnight = leg("retour", (2027, 2, 3), (22, 30), (0, 30), 100)
    ok = leg("aller", (2027, 1, 27), (10, 0), (12, 50), 100)
    assert combine.painful_notes(early) == ["départ à 6h05 (aller)"]
    assert combine.painful_notes(late) == ["arrivée à 23h40 (retour)"]
    assert combine.painful_notes(overnight) == ["arrivée à 0h30 (retour)"]
    assert combine.painful_notes(ok) == []


def test_build_combos_respects_stay_and_airports():
    req = request()
    o = leg("aller", (2027, 1, 27), (10, 0), (12, 50), 300)
    i_ok = leg("retour", (2027, 2, 3), (14, 0), (18, 50), 280)      # 7 jours
    i_short = leg("retour", (2027, 1, 30), (14, 0), (18, 50), 100)  # 3 jours : hors plage
    i_cdg = leg("retour", (2027, 2, 3), (14, 0), (18, 50), 100, destination="CDG")
    combos = combine.build_combos([o], [i_ok, i_short, i_cdg], req)
    assert len(combos) == 1 and combos[0].total == 580
    # CDG accepté seulement si coché
    req2 = request(origins=("ORY", "CDG"))
    assert len(combine.build_combos([o], [i_ok, i_short, i_cdg], req2)) == 2


def test_bag_cost_unknown_and_known(monkeypatch):
    o = leg("aller", (2027, 1, 27), (10, 0), (12, 50), 300, airline="Transavia")
    i = leg("retour", (2027, 2, 3), (14, 0), (18, 50), 280, airline="Transavia")
    # cabine seule : 0 €
    c = combine.build_combos([o], [i], request())[0]
    assert c.bag_cost == 0 and c.total == 580
    # 1 bagage, tarif inconnu : None, total = billets seuls
    c = combine.build_combos([o], [i], request(checked_bags_per_pax=1))[0]
    assert c.bag_cost is None and "tarif à vérifier" in combine.explain(c, c)
    # 1 bagage, tarif connu 30 € : 30 × 1 × 3 sièges × 2 trajets
    monkeypatch.setitem(config.BAGGAGE_FEE_EUR, "transavia", 30.0)
    c = combine.build_combos([o], [i], request(checked_bags_per_pax=1))[0]
    assert c.bag_cost == 180 and c.total == 760


def sample_combos():
    req = request()
    outs = [
        leg("aller", (2027, 1, 27), (6, 0), (8, 50), 200, "Transavia", number="TO 3070"),   # pas cher, tôt
        leg("aller", (2027, 1, 27), (11, 0), (13, 50), 260, "Royal Air Maroc", number="AT 761"),
        leg("aller", (2027, 1, 25), (12, 0), (14, 50), 250, "Air Arabia", number="3O 102"),
    ]
    ins = [
        leg("retour", (2027, 2, 3), (20, 30), (23, 55), 150, "Transavia", number="TO 3071"),  # pas cher, tard
        leg("retour", (2027, 2, 3), (14, 0), (18, 50), 210, "Royal Air Maroc", number="AT 760"),
        leg("retour", (2027, 2, 1), (15, 0), (19, 50), 190, "Air Arabia", number="3O 103"),
    ]
    return req, combine.build_combos(outs, ins, req)


def test_five_varied_proposals_ranked():
    req, combos = sample_combos()
    props = combine.pick_proposals(combos)
    assert len(props) == 5
    labels = {l for p in props for l in p.labels}
    assert {"Le moins cher", "Meilleur compromis", "Meilleurs horaires",
            "1 seul billet", "Autre date"} <= labels
    scores = [combine.score(p) for p in props]
    assert scores == sorted(scores)                      # classées du meilleur au moins bon
    cheapest = next(p for p in props if "Le moins cher" in p.labels)
    assert cheapest.total == min(c.total for c in combos) == 350
    assert cheapest.painful                              # le moins cher a des horaires pénibles
    compromise = next(p for p in props if "Meilleur compromis" in p.labels)
    assert not compromise.painful
    assert "par rapport au moins cher" in compromise.explanation
    assert "Sans horaire pénible" in compromise.explanation
    assert all(p.explanation for p in props)
    assert len({p.key() for p in props}) == 5            # pas de doublon
    # "Alternative" seulement pour les propositions qui n'ont pas d'autre étiquette
    assert all(p.labels == ["Alternative"] or "Alternative" not in p.labels for p in props)


def test_two_tickets_flagged():
    req, combos = sample_combos()
    mixed = next(c for c in combos if not c.same_airline)
    assert "2 billets séparés" in combine.explain(mixed, mixed)


def test_best_day_advice():
    req, combos = sample_combos()
    msg = combine.best_day_advice(combos, req)
    assert "Ta date" in msg or "plutôt que" in msg
    req_other = request(target_date=date(2027, 1, 25))
    msg = combine.best_day_advice(combos, req_other)
    assert "plutôt que le lun. 25 janv." in msg and "d'économie" in msg
    assert "Aucun vol direct" in combine.best_day_advice(combos, request(target_date=date(2027, 1, 26)))
    assert combine.best_day_advice([], req) == "Aucun vol direct trouvé sur cette période."


def test_price_verdict_and_format():
    assert combine.price_verdict("low")[0] == "bas"
    assert combine.price_verdict("HIGH")[1].startswith("Attendez")
    assert combine.price_verdict(None)[0] == "inconnu"
    assert combine.eur(1234.4) == "1 234 €"
    assert combine.fr_day(date(2027, 1, 27)) == "mer. 27 janv."


def test_calendar_min_per_pair():
    _, combos = sample_combos()
    grid = combine.calendar(combos)
    assert grid[(date(2027, 1, 27), date(2027, 2, 3))] == 350


def test_empty():
    assert combine.pick_proposals([]) == []
