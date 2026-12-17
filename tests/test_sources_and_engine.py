from datetime import date, datetime

import pytest

from flyli.engine import run_search
from flyli.sources.base import CurrencyMismatch, SourceError, SourceResult
from flyli.sources.fastflights_src import parse_fastflights, to_price
from flyli.sources.ignav_src import find_match, parse_ignav
from flyli.sources.serpapi_src import parse_serpapi
from flyli.verify import LegCheck, OutOfCredit, verify_proposals
from helpers import leg, request


# ---------- SerpApi ----------

SERP = {
    "search_parameters": {"currency": "EUR"},
    "search_metadata": {"google_flights_url": "https://google.com/travel/flights?x"},
    "best_flights": [{"price": 312, "flights": [{
        "departure_airport": {"id": "ORY", "time": "2027-01-27 10:05"},
        "arrival_airport": {"id": "CMN", "time": "2027-01-27 12:55"},
        "airline": "Royal Air Maroc", "flight_number": "AT 761"}]}],
    "other_flights": [{"price": 150, "flights": [{}, {}]}],   # avec escale : ignoré
    "price_insights": {"price_level": "low"},
}


def test_parse_serpapi():
    r = parse_serpapi(SERP, "aller", "ORY", "CMN")
    assert len(r.legs) == 1 and r.price_level == "low"
    l = r.legs[0]
    assert l.price == 312 and l.airline == "Royal Air Maroc" and l.departure == datetime(2027, 1, 27, 10, 5)
    with pytest.raises(CurrencyMismatch):
        parse_serpapi({**SERP, "search_parameters": {"currency": "USD"}}, "aller", "ORY", "CMN")
    with pytest.raises(SourceError):
        parse_serpapi({"error": "quota"}, "aller", "ORY", "CMN")


# ---------- Ignav ----------

IGNAV = {"itineraries": [
    {"price": {"amount": 305.0, "currency": "EUR", "status": "verified"},
     "outbound": {"carrier": "Royal Air Maroc", "segments": [{
         "marketing_carrier_code": "AT", "flight_number": "761",
         "operating_carrier_name": "Royal Air Maroc",
         "departure_airport": "ORY", "arrival_airport": "CMN",
         "departure_time_local": "2027-01-27T10:05:00", "arrival_time_local": "2027-01-27T12:55:00"}]},
     "baggage_pricing": {"status": "estimated", "checked_bags": 60}, "ignav_id": "x"},
    {"price": {"amount": 99.0, "currency": "USD"}, "outbound": {"segments": [{}]}},
]}


def test_parse_ignav_and_match():
    found = parse_ignav(IGNAV, "aller", "ORY", "CMN")
    assert len(found) == 1                       # le prix en USD est ignoré
    l, bag = found[0]
    assert l.price == 305 and bag == 60 and l.flight_number == "AT 761"
    mine = leg("aller", (2027, 1, 27), (10, 5), (12, 55), 312, number="AT761")
    assert find_match(mine, found) is not None
    by_time = leg("aller", (2027, 1, 27), (10, 5), (12, 55), 312)
    assert find_match(by_time, found) is not None
    other = leg("aller", (2027, 1, 27), (15, 0), (17, 50), 312, number="AT 999")
    assert find_match(other, found) is None


# ---------- fast-flights ----------

class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def test_parse_fastflights_defensive():
    seg = Obj(from_airport=Obj(code="ORY"), to_airport=Obj(code="CMN"),
              departure=Obj(date=(2027, 1, 27), time=(10, 5)),
              arrival=Obj(date=(2027, 1, 27), time=(12, 55)), flight_number="AT 761")
    res = [Obj(price=312, airlines=["Royal Air Maroc"], flights=[seg]),
           Obj(price=150, airlines=["X"], flights=[seg, seg])]          # escale : ignoré
    r = parse_fastflights(res, "aller", "ORY", "CMN")
    assert len(r.legs) == 1 and r.legs[0].departure == datetime(2027, 1, 27, 10, 5)
    with pytest.raises(SourceError):
        parse_fastflights([Obj(foo=1)], "aller", "ORY", "CMN")          # format inconnu


def test_to_price():
    assert to_price("1 234 €") == 1234
    assert to_price("€1,234") == 1234
    assert to_price("312,50 €") == 312.5
    assert to_price("1.234,56 €") == 1234.56
    assert to_price(312) == 312
    with pytest.raises(CurrencyMismatch):
        to_price("$312")


# ---------- Moteur : bascule et contrôle ----------

class FakeSource:
    def __init__(self, name, legs_by_key=None, fail=False):
        self.name, self.legs, self.fail, self.calls = name, legs_by_key or {}, fail, 0

    def search_one_way(self, origin, destination, day, direction, req):
        self.calls += 1
        if self.fail:
            raise SourceError("bloqué")
        return SourceResult(legs=self.legs.get((direction, day), []), price_level="typical")


def fake_legs():
    d = {}
    d[("aller", date(2027, 1, 27))] = [
        leg("aller", (2027, 1, 27), (6, 0), (8, 50), 200, "Transavia", number="TO 3070"),
        leg("aller", (2027, 1, 27), (11, 0), (13, 50), 260, "Royal Air Maroc", number="AT 761")]
    d[("retour", date(2027, 2, 3))] = [
        leg("retour", (2027, 2, 3), (20, 30), (23, 55), 150, "Transavia", number="TO 3071"),
        leg("retour", (2027, 2, 3), (14, 0), (18, 50), 210, "Royal Air Maroc", number="AT 760")]
    return d


class FakeVerifier:
    name = "Ignav"

    def __init__(self, delta=0.0, out_of_credit_after=None):
        self.delta, self.calls, self.limit = delta, 0, out_of_credit_after

    def check_leg(self, l, req):
        self.calls += 1
        if self.limit is not None and self.calls > self.limit:
            raise OutOfCredit()
        return LegCheck(price=l.price + self.delta)


def test_engine_fallback_and_verification():
    primary = FakeSource("Google Flights", fail=True)
    backup = FakeSource("SerpApi", fake_legs())
    out = run_search(request(), [primary, backup], FakeVerifier())
    assert primary.calls == backup.calls == 18
    assert out.sources_used == {"SerpApi": 18}
    assert len(out.proposals) == 4                      # 2 allers × 2 retours
    assert all(p.verification.status == "confirmé" for p in out.proposals)
    assert out.price_level == "normal"
    assert out.errors and "bloqué" in out.errors[0]


def test_verification_gap_and_credit():
    out = run_search(request(), [FakeSource("G", fake_legs())], FakeVerifier(delta=30))
    assert all(p.verification.status == "écart" and p.verification.gap == 60 for p in out.proposals)
    out = run_search(request(), [FakeSource("G", fake_legs())], FakeVerifier(out_of_credit_after=1))
    statuses = [p.verification.status for p in out.proposals]
    assert "non vérifié" in statuses
    assert any("épuisé" in p.verification.note for p in out.proposals if p.verification.status == "non vérifié")


def test_verification_cap_and_absent():
    req, legs = request(), fake_legs()
    from flyli import combine
    combos = combine.build_combos(legs[("aller", date(2027, 1, 27))], legs[("retour", date(2027, 2, 3))], req)
    props = combine.pick_proposals(combos)
    v = FakeVerifier()
    used = verify_proposals(props, v, req, max_requests=2)
    assert used == 2 and v.calls == 2
    assert any(p.verification.status == "non vérifié" for p in props)
    used = verify_proposals(props, None, req)
    assert used == 0 and all(p.verification.status == "non vérifié" for p in props)


def test_bag_cost_filled_by_verifier():
    req = request(checked_bags_per_pax=1)
    legs = fake_legs()
    from flyli import combine
    combos = combine.build_combos(legs[("aller", date(2027, 1, 27))], legs[("retour", date(2027, 2, 3))], req)
    props = combine.pick_proposals(combos)
    assert all(p.bag_cost is None for p in props)

    class BagVerifier(FakeVerifier):
        def check_leg(self, l, r):
            return LegCheck(price=l.price, bag_price=45.0)

    verify_proposals(props, BagVerifier(), req)
    assert all(p.bag_cost == 90 for p in props)


def test_no_flights():
    out = run_search(request(), [FakeSource("G", {})], None)
    assert out.proposals == [] and out.best_day.startswith("Aucun vol direct")


def test_progress_callback():
    calls = []
    run_search(request(), [FakeSource("G", fake_legs())], FakeVerifier(),
               on_progress=lambda d, t, step: calls.append((d, t, step)))
    flights = [c for c in calls if c[2] == "Recherche des vols"]
    assert [c[0] for c in flights] == list(range(1, 19)) and all(c[1] == 18 for c in flights)
    assert calls[-1][2].startswith("Double contrôle")
