"""Source Ignav — seconde source indépendante, utilisée pour contrôler les 5 propositions.

Crédit gratuit de 1 000 requêtes, sans carte bancaire : sans carte enregistrée,
Ignav ne peut rien facturer ; quand le crédit est épuisé il répond 402 et l'appli
affiche simplement "non vérifié"."""
from __future__ import annotations

from datetime import date
from typing import Optional

import requests

from ..models import Leg, SearchRequest
from ..verify import LegCheck, OutOfCredit
from .base import SourceError, SourceResult, flight_digits, parse_dt

URL = "https://ignav.com/api/fares/one-way"


def _seg_airport(seg: dict, side: str) -> str:
    v = seg.get(f"{side}_airport") or (seg.get(side) or {}).get("airport") or seg.get("airport")
    if isinstance(v, dict):
        v = v.get("code") or v.get("iata") or v.get("id")
    return str(v or "")


def _checked_bag_price(it: dict) -> Optional[float]:
    bp = it.get("baggage_pricing") or {}
    status = str(bp.get("status", "")).lower()
    if status == "reported_included":
        return 0.0
    if status != "estimated":
        return None
    v = bp.get("checked_bags")
    if isinstance(v, dict):
        v = v.get("amount", v.get("total"))
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse_ignav(data: dict, direction: str, origin: str, destination: str) -> list[tuple[Leg, Optional[float]]]:
    """Renvoie la liste des vols directs (Leg, prix bagages soute estimé)."""
    out = []
    for it in data.get("itineraries") or []:
        leg_d = it.get("outbound") or {}
        segs = leg_d.get("segments") or []
        price = (it.get("price") or {})
        if len(segs) != 1 or price.get("amount") is None:
            continue
        if str(price.get("currency", "EUR")).upper() != "EUR":
            continue
        s = segs[0]
        dep = parse_dt(s.get("departure_time_local"))
        arr = parse_dt(s.get("arrival_time_local"))
        if not dep or not arr:
            continue
        code = s.get("marketing_carrier_code", "")
        leg = Leg(direction=direction, origin=_seg_airport(s, "departure") or origin,
                  destination=_seg_airport(s, "arrival") or destination,
                  departure=dep, arrival=arr,
                  airline=s.get("operating_carrier_name") or leg_d.get("carrier") or code,
                  flight_number=f"{code} {s.get('flight_number', '')}".strip(),
                  price=float(price["amount"]), currency="EUR", source="Ignav")
        out.append((leg, _checked_bag_price(it)))
    return out


def find_match(leg: Leg, candidates: list[tuple[Leg, Optional[float]]]) -> Optional[tuple[Leg, Optional[float]]]:
    """Retrouve le même vol : même numéro de vol, sinon même heure de départ."""
    num = flight_digits(leg.flight_number)
    if num:
        for c in candidates:
            if flight_digits(c[0].flight_number) == num:
                return c
    for c in candidates:
        if c[0].departure == leg.departure:
            return c
    return None


class IgnavSource:
    name = "Ignav"

    def __init__(self, api_key: str, timeout: int = 30):
        self.api_key = api_key
        self.timeout = timeout

    def _call(self, origin: str, destination: str, day: date, req: SearchRequest) -> dict:
        p = req.passengers
        body = {
            "origin": origin, "destination": destination, "departure_date": day.isoformat(),
            "adults": p.adults, "children": p.children, "infants_on_lap": p.infants,
            "max_stops": 0, "market": "FR", "checked_bags": req.checked_bags_per_pax,
        }
        try:
            r = requests.post(URL, json=body, timeout=self.timeout,
                              headers={"X-Api-Key": self.api_key})
        except requests.RequestException as e:
            raise SourceError(f"Ignav injoignable : {e}") from e
        if r.status_code == 402:
            raise OutOfCredit("Crédit Ignav épuisé")
        if r.status_code != 200:
            raise SourceError(f"Ignav a répondu {r.status_code}")
        return r.json()

    # Utilisée comme "vérificateur"
    def check_leg(self, leg: Leg, req: SearchRequest) -> Optional[LegCheck]:
        data = self._call(leg.origin, leg.destination, leg.day, req)
        m = find_match(leg, parse_ignav(data, leg.direction, leg.origin, leg.destination))
        if m is None:
            return None
        return LegCheck(price=m[0].price, bag_price=m[1])

    # Utilisable aussi comme source de secours (consomme le crédit !)
    def search_one_way(self, origin: str, destination: str, day: date,
                       direction: str, req: SearchRequest) -> SourceResult:
        data = self._call(origin, destination, day, req)
        return SourceResult(legs=[l for l, _ in parse_ignav(data, direction, origin, destination)])
