"""Calcul des dates à chercher."""
from __future__ import annotations

from datetime import date, timedelta

from .models import SearchRequest


def outbound_dates(req: SearchRequest) -> list[date]:
    return [req.target_date + timedelta(days=d)
            for d in range(-req.date_flex, req.date_flex + 1)]


def stay_range(req: SearchRequest) -> tuple[int, int]:
    return max(1, req.stay_days - req.stay_flex), req.stay_days + req.stay_flex


def inbound_dates(req: SearchRequest) -> list[date]:
    lo, hi = stay_range(req)
    outs = outbound_dates(req)
    first, last = outs[0] + timedelta(days=lo), outs[-1] + timedelta(days=hi)
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def estimated_requests(req: SearchRequest) -> int:
    """Nombre de requêtes de prix qu'une recherche va consommer (hors contrôle Ignav)."""
    return len(req.origins) * (len(outbound_dates(req)) + len(inbound_dates(req)))
