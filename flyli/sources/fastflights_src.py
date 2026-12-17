"""Source fast-flights (Google Flights, gratuite, sans clé).

Attention : ce n'est pas une API officielle. Le format de ses résultats n'est pas
documenté, donc la lecture ci-dessous est volontairement prudente : si quelque chose
ne colle pas, elle lève SourceError et l'appli bascule sur la source de secours."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from ..models import Leg, SearchRequest
from .base import CurrencyMismatch, SourceError, SourceResult, parse_dt


def _get(obj: Any, *names: str, default=None):
    for n in names:
        if isinstance(obj, dict) and n in obj:
            return obj[n]
        if hasattr(obj, n):
            return getattr(obj, n)
    return default


def to_datetime(v: Any) -> Optional[datetime]:
    """Convertit les différentes formes d'heure possibles en datetime."""
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.replace(tzinfo=None)
    dt = parse_dt(v) if isinstance(v, str) else None
    if dt:
        return dt
    d, t = _get(v, "date"), _get(v, "time")
    try:
        if isinstance(d, (tuple, list)) and isinstance(t, (tuple, list)):
            return datetime(int(d[0]), int(d[1]), int(d[2]), int(t[0]), int(t[1]) if len(t) > 1 else 0)
        if isinstance(d, date) and isinstance(t, (tuple, list)):
            return datetime(d.year, d.month, d.day, int(t[0]), int(t[1]) if len(t) > 1 else 0)
    except (TypeError, ValueError, IndexError):
        return None
    return None


def to_price(v: Any) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v)
    if "$" in s or "US" in s.upper():
        raise CurrencyMismatch(f"fast-flights renvoie des prix en dollars ({s})")
    digits = "".join(ch for ch in s if ch.isdigit() or ch in ".,")
    # Séparateur de milliers (',' ou '.' suivi de 3 chiffres) vs décimales (2 chiffres)
    last = max(digits.rfind(","), digits.rfind("."))
    if last >= 0:
        head, tail = digits[:last], digits[last + 1:]
        head = head.replace(",", "").replace(".", "")
        digits = head + tail if len(tail) == 3 else head + "." + tail
    try:
        return float(digits)
    except ValueError:
        return None


def _airport(v: Any) -> str:
    if isinstance(v, str):
        return v
    return str(_get(v, "code", "iata", "id", default="") or "")


def parse_fastflights(res: Any, direction: str, origin: str, destination: str) -> SourceResult:
    items = _get(res, "flights", default=res)
    try:
        items = list(items or [])
    except TypeError as e:
        raise SourceError("Format fast-flights inattendu") from e
    legs = []
    for it in items:
        segs = _get(it, "flights", "segments", default=None)
        if segs is not None:
            segs = list(segs)
            if len(segs) != 1:
                continue
            seg = segs[0]
        else:
            seg = it
            if (_get(it, "stops", default=0) or 0) != 0:
                continue
        price = to_price(_get(it, "price"))
        dep = to_datetime(_get(seg, "departure", "departure_time"))
        arr = to_datetime(_get(seg, "arrival", "arrival_time"))
        if price is None or dep is None or arr is None:
            continue
        airlines = _get(it, "airlines", "name", default="?")
        airline = airlines[0] if isinstance(airlines, (list, tuple)) and airlines else str(airlines)
        legs.append(Leg(direction=direction,
                        origin=_airport(_get(seg, "from_airport", default=origin)) or origin,
                        destination=_airport(_get(seg, "to_airport", default=destination)) or destination,
                        departure=dep, arrival=arr, airline=airline,
                        flight_number=str(_get(seg, "flight_number", "number", default="") or ""),
                        price=price, currency="EUR", source="Google Flights"))
    if items and not legs:
        raise SourceError("fast-flights : résultats illisibles (format changé ?)")
    level = _get(res, "current_price", default=None)
    if level is None:
        level = _get(_get(res, "price_insights", default={}) or {}, "price_level", default=None)
    return SourceResult(legs=legs, price_level=str(level).lower() if level else None)


class FastFlightsSource:
    name = "Google Flights"

    def search_one_way(self, origin: str, destination: str, day: date,
                       direction: str, req: SearchRequest) -> SourceResult:
        try:
            from fast_flights import FlightQuery, Passengers, create_query, get_flights
        except ImportError as e:
            raise SourceError("fast-flights n'est pas installé") from e
        p = req.passengers
        try:
            pax = Passengers(adults=p.adults, children=p.children, infants_on_lap=p.infants)
        except TypeError:
            pax = Passengers(adults=p.adults, children=p.children)
        try:
            query = create_query(
                flights=[FlightQuery(date=day.isoformat(), from_airport=origin,
                                     to_airport=destination, max_stops=0)],
                seat="economy", trip="one-way", passengers=pax,
                language="fr", currency="EUR",
            )
            res = get_flights(query)
        except Exception as e:  # blocage Google, format changé, réseau...
            raise SourceError(f"fast-flights : {type(e).__name__}: {e}") from e
        return parse_fastflights(res, direction, origin, destination)
