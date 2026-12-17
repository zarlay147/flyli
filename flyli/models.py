"""Structures de données de Flyli.

Un "Leg" = un vol direct (un aller OU un retour).
Une "Combo" = un aller + un retour.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


@dataclass(frozen=True)
class Passengers:
    adults: int = 1
    children: int = 0          # 2 à 11 ans
    infants: int = 0           # moins de 2 ans, sur les genoux

    @property
    def seats(self) -> int:
        """Nombre de sièges (les bébés sur les genoux n'ont pas de siège)."""
        return self.adults + self.children

    @property
    def total(self) -> int:
        return self.adults + self.children + self.infants


@dataclass(frozen=True)
class SearchRequest:
    destination: str                 # code aéroport, ex. "CMN"
    origins: tuple[str, ...]         # ex. ("ORY",) ou ("ORY", "CDG")
    target_date: date                # date d'aller souhaitée
    date_flex: int                   # ± N jours autour de target_date
    stay_days: int                   # durée du séjour souhaitée
    stay_flex: int                   # ± N jours sur la durée
    passengers: Passengers = Passengers()
    checked_bags_per_pax: int = 0    # 0 = cabine seule


@dataclass
class Leg:
    direction: str                   # "aller" ou "retour"
    origin: str
    destination: str
    departure: datetime              # heure locale
    arrival: datetime                # heure locale
    airline: str                     # nom affiché, ex. "Royal Air Maroc"
    price: float                     # prix total pour tous les voyageurs, sans bagage soute, en EUR
    flight_number: str = ""
    currency: str = "EUR"
    source: str = ""
    booking_url: str = ""

    @property
    def day(self) -> date:
        return self.departure.date()

    def key(self) -> tuple:
        """Identifiant d'un vol précis (pour dédoublonner et vérifier)."""
        return (self.direction, self.origin, self.destination,
                self.departure.isoformat(timespec="minutes"), self.airline.lower())


@dataclass
class Verification:
    status: str                      # "confirmé", "écart", "non vérifié"
    other_price: Optional[float] = None
    gap: Optional[float] = None
    note: str = ""


@dataclass
class Combo:
    outbound: Leg
    inbound: Leg
    bag_cost: Optional[float]        # None = tarif inconnu ("à vérifier")
    painful: list[str] = field(default_factory=list)   # descriptions des horaires pénibles
    labels: list[str] = field(default_factory=list)
    explanation: str = ""
    verification: Optional[Verification] = None

    @property
    def ticket_price(self) -> float:
        return self.outbound.price + self.inbound.price

    @property
    def total(self) -> float:
        """Coût total connu (billets + bagages si le tarif est connu)."""
        return self.ticket_price + (self.bag_cost or 0.0)

    @property
    def stay_days(self) -> int:
        return (self.inbound.day - self.outbound.day).days

    @property
    def same_airline(self) -> bool:
        return self.outbound.airline.lower() == self.inbound.airline.lower()

    def key(self) -> tuple:
        return (self.outbound.key(), self.inbound.key())
