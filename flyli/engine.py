"""Orchestration d'une recherche : interroger les sources, combiner, classer, contrôler."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Optional, Sequence

from . import combine
from .dates import inbound_dates, outbound_dates
from .models import Combo, Leg, SearchRequest
from .sources.base import PriceSource, SourceError, SourceResult
from .verify import Verifier, verify_proposals


@dataclass
class SearchOutcome:
    proposals: list[Combo]
    combos: list[Combo]
    best_day: str
    price_level: str
    price_advice: str
    calendar: dict
    sources_used: dict = field(default_factory=dict)   # nom de source -> nb de requêtes réussies
    errors: list[str] = field(default_factory=list)
    verify_requests: int = 0


def fetch_with_fallback(sources: Sequence[PriceSource], origin: str, destination: str,
                        day: date, direction: str, req: SearchRequest
                        ) -> tuple[Optional[SourceResult], Optional[str], list[str]]:
    """Essaie chaque source dans l'ordre ; renvoie (résultat, source utilisée, erreurs)."""
    errors = []
    for src in sources:
        try:
            return src.search_one_way(origin, destination, day, direction, req), src.name, errors
        except SourceError as e:
            errors.append(f"{src.name} ({direction} {day.isoformat()}) : {e}")
    return None, None, errors


def run_search(req: SearchRequest, sources: Sequence[PriceSource],
               verifier: Optional[Verifier] = None, workers: int = 3,
               on_progress: Optional[Callable[[int, int, str], None]] = None) -> SearchOutcome:
    """on_progress(fait, total, étape) est appelé dans le fil principal (compatible Streamlit)."""
    jobs = []
    for origin in req.origins:
        jobs += [(origin, req.destination, d, "aller") for d in outbound_dates(req)]
        jobs += [(req.destination, origin, d, "retour") for d in inbound_dates(req)]

    def run(job):
        o, dst, d, direction = job
        return job, fetch_with_fallback(sources, o, dst, d, direction, req)

    results = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        futures = [ex.submit(run, j) for j in jobs]
        for done, fut in enumerate(as_completed(futures), start=1):
            results.append(fut.result())
            if on_progress:
                on_progress(done, len(jobs), "Recherche des vols")

    outs: dict[tuple, Leg] = {}
    ins: dict[tuple, Leg] = {}
    used: dict[str, int] = {}
    errors: list[str] = []
    level: Optional[str] = None
    for (o, dst, d, direction), (res, src_name, errs) in results:
        errors += errs
        if res is None:
            continue
        used[src_name] = used.get(src_name, 0) + 1
        if direction == "aller" and res.price_level and (level is None or d == req.target_date):
            level = res.price_level
        target = outs if direction == "aller" else ins
        for leg in res.legs:
            if leg.currency != "EUR":
                continue
            k = leg.key()
            if k not in target or leg.price < target[k].price:
                target[k] = leg

    combos = combine.build_combos(outs.values(), ins.values(), req)
    proposals = combine.pick_proposals(combos)
    if on_progress:
        on_progress(len(jobs), len(jobs), "Double contrôle des meilleures propositions")
    n_verif = verify_proposals(proposals, verifier, req)
    # Après contrôle, certains coûts bagages ont pu être complétés : on réécrit les explications.
    if proposals:
        cheapest = min(combos, key=lambda c: (c.total, combine.score(c)))
        for c in proposals:
            c.explanation = combine.explain(c, cheapest)
    label, advice = combine.price_verdict(level)
    return SearchOutcome(proposals=proposals, combos=combos,
                         best_day=combine.best_day_advice(combos, req),
                         price_level=label, price_advice=advice,
                         calendar=combine.calendar(combos), sources_used=used,
                         errors=errors, verify_requests=n_verif)
