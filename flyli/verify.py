"""Double contrôle des propositions avec une seconde source indépendante (Ignav)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol

from . import config
from .models import Combo, Leg, SearchRequest, Verification


@dataclass
class LegCheck:
    price: float                       # prix du même vol chez la seconde source (tous voyageurs)
    bag_price: Optional[float] = None  # coût des bagages soute estimé par la source, si connu


class Verifier(Protocol):
    name: str

    def check_leg(self, leg: Leg, req: SearchRequest) -> Optional[LegCheck]:
        """Prix du même vol, ou None si introuvable. Lève OutOfCredit si le crédit est épuisé."""
        ...


class OutOfCredit(Exception):
    """La seconde source refuse de répondre (crédit gratuit épuisé)."""


def within_tolerance(a: float, b: float) -> bool:
    return abs(a - b) <= max(config.VERIFY_TOLERANCE_EUR, config.VERIFY_TOLERANCE_PCT * max(a, b))


def verify_proposals(proposals: list[Combo], verifier: Optional[Verifier],
                     req: SearchRequest,
                     max_requests: int = config.IGNAV_MAX_REQUESTS_PER_SEARCH) -> int:
    """Remplit combo.verification pour chaque proposition. Renvoie le nombre de requêtes utilisées."""
    if verifier is None:
        for c in proposals:
            c.verification = Verification("non vérifié", note="Seconde source non configurée.")
        return 0

    cache: dict[tuple, Optional[LegCheck]] = {}
    used = 0
    stopped_reason = ""
    for c in proposals:
        checks = []
        for leg in (c.outbound, c.inbound):
            k = leg.key()
            if k not in cache:
                if stopped_reason or used >= max_requests:
                    stopped_reason = stopped_reason or "Plafond de contrôles atteint pour cette recherche."
                    checks.append(None)
                    continue
                try:
                    used += 1
                    cache[k] = verifier.check_leg(leg, req)
                except OutOfCredit:
                    stopped_reason = "Crédit gratuit de la seconde source épuisé."
                    checks.append(None)
                    continue
                except Exception as e:  # source en panne : on n'empêche pas l'affichage
                    cache[k] = None
                    c_note = f"Seconde source indisponible ({type(e).__name__})."
                    checks.append(None)
                    c.verification = Verification("non vérifié", note=c_note)
                    continue
            checks.append(cache[k])

        if any(x is None for x in checks):
            if c.verification is None:
                c.verification = Verification(
                    "non vérifié",
                    note=stopped_reason or "Vol introuvable chez la seconde source.")
            continue

        other = checks[0].price + checks[1].price
        # Si notre barème bagages est inconnu, on reprend l'estimation de la seconde source.
        if c.bag_cost is None and all(x.bag_price is not None for x in checks):
            c.bag_cost = checks[0].bag_price + checks[1].bag_price
        gap = other - c.ticket_price
        if within_tolerance(other, c.ticket_price):
            c.verification = Verification("confirmé", other_price=other, gap=gap)
        else:
            c.verification = Verification("écart", other_price=other, gap=gap,
                                          note="Vérifie sur le site de la compagnie avant de payer.")
    return used
