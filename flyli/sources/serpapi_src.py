"""Source SerpApi (Google Flights) — documentée, payante au-delà de 250 recherches/mois.
On ne l'utilise qu'en secours ; elle permet de forcer la France et l'euro."""
from __future__ import annotations

from datetime import date

import requests

from ..models import Leg, SearchRequest
from .base import CurrencyMismatch, SourceError, SourceResult, parse_dt

URL = "https://serpapi.com/search.json"


def parse_serpapi(data: dict, direction: str, origin: str, destination: str) -> SourceResult:
    if "error" in data:
        raise SourceError(f"SerpApi : {data['error']}")
    currency = (data.get("search_parameters") or {}).get("currency", "EUR")
    if currency.upper() != "EUR":
        raise CurrencyMismatch(f"SerpApi renvoie des prix en {currency}")
    booking = (data.get("search_metadata") or {}).get("google_flights_url", "")
    legs = []
    for item in (data.get("best_flights") or []) + (data.get("other_flights") or []):
        segs = item.get("flights") or []
        price = item.get("price")
        if len(segs) != 1 or price is None:       # vols directs uniquement
            continue
        s = segs[0]
        dep = parse_dt((s.get("departure_airport") or {}).get("time"))
        arr = parse_dt((s.get("arrival_airport") or {}).get("time"))
        if not dep or not arr:
            continue
        legs.append(Leg(direction=direction, origin=origin, destination=destination,
                        departure=dep, arrival=arr, airline=s.get("airline", "?"),
                        flight_number=s.get("flight_number", ""), price=float(price),
                        currency="EUR", source="SerpApi", booking_url=booking))
    level = (data.get("price_insights") or {}).get("price_level")
    return SourceResult(legs=legs, price_level=level)


class SerpApiSource:
    name = "SerpApi"

    def __init__(self, api_key: str, timeout: int = 30):
        self.api_key = api_key
        self.timeout = timeout

    def search_one_way(self, origin: str, destination: str, day: date,
                       direction: str, req: SearchRequest) -> SourceResult:
        p = req.passengers
        params = {
            "engine": "google_flights", "type": "2",          # 2 = aller simple
            "departure_id": origin, "arrival_id": destination,
            "outbound_date": day.isoformat(),
            "currency": "EUR", "hl": "fr", "gl": "fr",
            "adults": p.adults, "children": p.children, "infants_on_lap": p.infants,
            "stops": "1",                                    # 1 = vols directs uniquement
            "api_key": self.api_key,
        }
        try:
            r = requests.get(URL, params=params, timeout=self.timeout)
        except requests.RequestException as e:
            raise SourceError(f"SerpApi injoignable : {e}") from e
        if r.status_code == 429:
            raise SourceError("Quota SerpApi atteint pour ce mois.")
        if r.status_code != 200:
            raise SourceError(f"SerpApi a répondu {r.status_code}")
        return parse_serpapi(r.json(), direction, origin, destination)
