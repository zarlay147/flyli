"""Cœur de Flyli : combiner les allers et les retours, calculer le coût réel,
classer en rapport qualité-prix et rédiger les conseils."""
from __future__ import annotations

from collections import OrderedDict
from datetime import date
from typing import Iterable, Optional

from . import config
from .dates import stay_range
from .models import Combo, Leg, SearchRequest

JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août",
        "sept.", "oct.", "nov.", "déc."]


# ---------- Mise en forme ----------

def fr_day(d: date) -> str:
    """Ex. : 'mar. 27 janv.'"""
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]}"


def eur(x: float) -> str:
    """Ex. : 1234.5 -> '1 235 €'"""
    return f"{x:,.0f} €".replace(",", " ")


def hhmm(dt) -> str:
    return f"{dt.hour}h{dt.minute:02d}"


# ---------- Coûts et horaires ----------

def leg_bag_cost(leg: Leg, req: SearchRequest) -> Optional[float]:
    """Coût des bagages en soute pour ce vol. None si le tarif de la compagnie est inconnu."""
    if req.checked_bags_per_pax <= 0:
        return 0.0
    fee = config.BAGGAGE_FEE_EUR.get(leg.airline.strip().lower())
    if fee is None:
        return None
    return fee * req.checked_bags_per_pax * req.passengers.seats


def painful_notes(leg: Leg) -> list[str]:
    notes = []
    if leg.departure.hour < config.EARLY_DEPARTURE_HOUR:
        notes.append(f"départ à {hhmm(leg.departure)} ({leg.direction})")
    next_day = leg.arrival.date() > leg.departure.date()
    if next_day or leg.arrival.hour >= config.LATE_ARRIVAL_HOUR:
        notes.append(f"arrivée à {hhmm(leg.arrival)} ({leg.direction})")
    return notes


def discomfort(leg: Leg) -> float:
    """Heures passées hors d'une plage confortable (départ après 9h, arrivée avant 21h)."""
    d = leg.departure.hour + leg.departure.minute / 60
    a = leg.arrival.hour + leg.arrival.minute / 60
    if leg.arrival.date() > leg.departure.date():
        a += 24
    return max(0.0, 9 - d) + max(0.0, a - 21)


def score(c: Combo) -> float:
    """Plus c'est bas, meilleur est le rapport qualité-prix."""
    s = c.total + config.PAINFUL_PENALTY_EUR * len(c.painful)
    s += config.CDG_PENALTY_EUR * sum(1 for leg in (c.outbound, c.inbound)
                                      if "CDG" in (leg.origin, leg.destination))
    return s


# ---------- Combinaisons ----------

def build_combos(outbound: Iterable[Leg], inbound: Iterable[Leg],
                 req: SearchRequest) -> list[Combo]:
    lo, hi = stay_range(req)
    ins = list(inbound)
    combos = []
    for o in outbound:
        for i in ins:
            stay = (i.day - o.day).days
            if not (lo <= stay <= hi):
                continue
            if i.origin != o.destination or i.destination not in req.origins:
                continue
            if i.departure <= o.arrival:
                continue
            b1, b2 = leg_bag_cost(o, req), leg_bag_cost(i, req)
            bag = None if (b1 is None or b2 is None) else b1 + b2
            combos.append(Combo(outbound=o, inbound=i, bag_cost=bag,
                                painful=painful_notes(o) + painful_notes(i)))
    return combos


def _add(chosen: "OrderedDict[tuple, Combo]", c: Optional[Combo], label: str) -> None:
    if c is None:
        return
    k = c.key()
    if k not in chosen:
        chosen[k] = c
    if label not in chosen[k].labels:
        chosen[k].labels.append(label)


def pick_proposals(combos: list[Combo], n: int = config.N_PROPOSALS) -> list[Combo]:
    """Choisit jusqu'à n propositions variées, classées de la meilleure à la moins bonne."""
    if not combos:
        return []
    for c in combos:
        c.labels = []
    by_score = sorted(combos, key=lambda c: (score(c), c.total))
    cheapest = min(combos, key=lambda c: (c.total, score(c)))
    smooth = [c for c in by_score if not c.painful]
    compromise = smooth[0] if smooth else by_score[0]
    best_hours = min(combos, key=lambda c: (discomfort(c.outbound) + discomfort(c.inbound), c.total))
    one_ticket = next((c for c in by_score if c.same_airline), None)
    other_date = next((c for c in by_score if c.outbound.day != cheapest.outbound.day), None)

    chosen: "OrderedDict[tuple, Combo]" = OrderedDict()
    _add(chosen, cheapest, "Le moins cher")
    _add(chosen, compromise, "Meilleur compromis")
    _add(chosen, best_hours, "Meilleurs horaires")
    _add(chosen, one_ticket, "1 seul billet")
    _add(chosen, other_date, "Autre date")
    for c in by_score:
        if len(chosen) >= n:
            break
        if c.key() not in chosen:
            _add(chosen, c, "Alternative")

    result = sorted(chosen.values(), key=lambda c: (score(c), c.total))[:n]
    for c in result:
        c.explanation = explain(c, cheapest)
    return result


# ---------- Conseils ----------

def explain(c: Combo, cheapest: Combo) -> str:
    parts = []
    if c.key() == cheapest.key():
        parts.append("Le prix le plus bas de ta période.")
    else:
        diff = c.total - cheapest.total
        if abs(diff) < 1:
            parts.append("Même prix que le moins cher.")
        else:
            parts.append(f"{'+' if diff > 0 else ''}{eur(diff)} par rapport au moins cher.")
        if cheapest.painful and not c.painful:
            parts.append(f"Sans horaire pénible (le moins cher a : {', '.join(cheapest.painful)}).")
    if c.painful:
        parts.append("Attention : " + ", ".join(c.painful) + ".")
    if not c.same_airline:
        parts.append(f"2 billets séparés ({c.outbound.airline} à l'aller, "
                     f"{c.inbound.airline} au retour).")
    if "CDG" in (c.outbound.origin, c.inbound.destination):
        parts.append("Passe par CDG.")
    if c.bag_cost is None:
        parts.append("Bagages en soute : tarif à vérifier.")
    return " ".join(parts)


def best_day_advice(combos: list[Combo], req: SearchRequest) -> str:
    if not combos:
        return "Aucun vol direct trouvé sur cette période."
    cheapest = min(combos, key=lambda c: c.total)
    on_target = [c for c in combos if c.outbound.day == req.target_date]
    if not on_target:
        return (f"Aucun vol direct le {fr_day(req.target_date)}. "
                f"Le moins cher part le {fr_day(cheapest.outbound.day)} ({eur(cheapest.total)}).")
    best_target = min(on_target, key=lambda c: c.total)
    saving = best_target.total - cheapest.total
    if saving < 5 or cheapest.outbound.day == req.target_date:
        return f"Ta date du {fr_day(req.target_date)} est déjà parmi les moins chères de la période."
    return (f"Pars le {fr_day(cheapest.outbound.day)} plutôt que le {fr_day(req.target_date)} : "
            f"{eur(saving)} d'économie.")


PRICE_LEVELS = {
    "low": ("bas", "Prenez : le prix est sous la normale pour cette ligne."),
    "typical": ("normal", "Prix correct : dans la moyenne habituelle."),
    "high": ("élevé", "Attendez si vous pouvez : le prix est au-dessus de la normale."),
}


def price_verdict(level: Optional[str]) -> tuple[str, str]:
    if not level or level.lower() not in PRICE_LEVELS:
        return ("inconnu", "Niveau du prix indisponible pour cette recherche.")
    return PRICE_LEVELS[level.lower()]


def calendar(combos: list[Combo]) -> dict[tuple[date, date], float]:
    """Prix total minimum pour chaque couple (date aller, date retour)."""
    grid: dict[tuple[date, date], float] = {}
    for c in combos:
        k = (c.outbound.day, c.inbound.day)
        if k not in grid or c.total < grid[k]:
            grid[k] = c.total
    return grid
