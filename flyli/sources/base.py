"""Interface commune à toutes les sources de prix."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, Protocol

from ..models import Leg, SearchRequest


class SourceError(Exception):
    """La source n'a pas pu répondre (panne, blocage, format inattendu)."""


class CurrencyMismatch(SourceError):
    """La source renvoie des prix dans une autre monnaie que l'euro."""


@dataclass
class SourceResult:
    legs: list[Leg] = field(default_factory=list)
    price_level: Optional[str] = None      # "low" / "typical" / "high" si la source le donne


class PriceSource(Protocol):
    name: str

    def search_one_way(self, origin: str, destination: str, day: date,
                       direction: str, req: SearchRequest) -> SourceResult:
        ...


def parse_dt(value) -> Optional[datetime]:
    """Accepte '2027-01-27 06:05', '2027-01-27T06:05:00', ou un datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    s = str(value).strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(s[:19] if fmt.endswith("%S") else s[:16], fmt)
        except ValueError:
            continue
    return None


def flight_digits(flight_number: str) -> str:
    """'AT 761' -> '761' ; 'TO4770' -> '4770' (pour comparer deux sources)."""
    return "".join(ch for ch in str(flight_number) if ch.isdigit()).lstrip("0")
