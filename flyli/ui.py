"""Habillage visuel de Flyli — thème « Lavande » (proposition A validée).

Fonctions pures qui renvoient du HTML : faciles à tester, indépendantes de Streamlit.
Tout texte venant d'une source de prix passe par esc() avant d'être affiché."""
from __future__ import annotations

from html import escape
from urllib.parse import quote

from . import combine, config
from .models import Combo, Leg, SearchRequest

# Palette Lavande
BG = "#F6F2FF"
SURFACE = "#FFFFFF"
SOFT = "#ECE4FF"
ACCENT = "#7C5CDB"
TEXT = "#2A2340"
MUTED = "#615A7C"
LINE = "#E7E0FA"
OK, OK_BG = "#1F7A55", "#E3F5EC"
WARN, WARN_BG = "#8A4B00", "#FFF1DC"
NEUTRAL_BG = "#F1EEF8"


def esc(x) -> str:
    return escape(str(x), quote=True)


STYLE = f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
html, body, [class*="st-"], .stMarkdown, button, input, textarea, select {{
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif !important;
}}
.stApp {{ background: {BG}; }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding-top: 4.5rem !important; max-width: 560px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.fl-head {{ display:flex; align-items:center; gap:10px; margin:4px 0 8px; }}
.fl-logo {{ width:36px; height:36px; border-radius:12px; background:{ACCENT}; display:flex; align-items:center; justify-content:center; }}
.fl-name {{ font-size:26px; font-weight:800; letter-spacing:-0.02em; color:{TEXT}; }}
.fl-sub {{ color:{MUTED}; font-size:14px; margin:-4px 0 10px 46px; }}
.fl-sky {{ position:relative; height:176px; border-radius:22px; overflow:hidden;
  background:linear-gradient(160deg,#E6DCFF 0%,#F8F4FF 100%); margin:6px 0 10px; }}
.fl-sky .fl-msg {{ position:absolute; left:16px; right:16px; bottom:14px; font-size:14px; font-weight:700; color:{TEXT}; }}
.fl-plane {{ position:absolute; left:120px; top:52px; animation:fl-fly 7s cubic-bezier(.45,0,.25,1) infinite; }}
.fl-bob {{ animation:fl-bob 2.8s ease-in-out infinite; }}
.fl-trail {{ position:absolute; left:20px; top:74px; width:110px; height:3px; border-radius:3px;
  background:linear-gradient(90deg,rgba(255,255,255,0) 0%,#FFFFFF 100%); opacity:.85;
  animation:fl-fly 7s cubic-bezier(.45,0,.25,1) infinite; }}
.fl-cloud {{ position:absolute; }}
.fl-c1 {{ animation:fl-drift 18s linear infinite; }}
.fl-c2 {{ animation:fl-drift 26s linear infinite; }}
.fl-c3 {{ animation:fl-drift 34s linear infinite; }}
@keyframes fl-fly {{ from {{ transform:translateX(-260px); }} to {{ transform:translateX(520px); }} }}
@keyframes fl-bob {{ 0%,100% {{ transform:translateY(0) rotate(-1.5deg); }} 50% {{ transform:translateY(-7px) rotate(1deg); }} }}
@keyframes fl-drift {{ from {{ transform:translateX(160px); }} to {{ transform:translateX(-620px); }} }}
@media (prefers-reduced-motion: reduce) {{ .fl-plane,.fl-bob,.fl-trail,.fl-c1,.fl-c2,.fl-c3 {{ animation:none; }} }}
.fl-chips {{ display:flex; flex-wrap:wrap; gap:8px; margin:4px 0 12px; }}
.fl-chip {{ font-size:13px; font-weight:600; padding:8px 12px; border-radius:999px; background:{SURFACE};
  border:1px solid {LINE}; color:{TEXT}; }}
.fl-advice {{ background:{SOFT}; border-radius:18px; padding:14px 16px; margin:0 0 14px; color:{TEXT}; }}
.fl-kicker {{ font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.06em; color:{MUTED}; }}
.fl-advice b {{ display:block; font-size:15px; margin:2px 0; }}
.fl-advice span {{ font-size:14px; color:{MUTED}; display:block; }}
.fl-card {{ background:{SURFACE}; border:1px solid {LINE}; border-radius:22px; padding:16px; margin:0 0 14px; color:{TEXT}; }}
.fl-top {{ display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; }}
.fl-pill {{ font-size:12px; font-weight:700; color:#FFFFFF; background:{ACCENT}; padding:5px 10px; border-radius:999px; }}
.fl-price {{ font-size:26px; font-weight:800; letter-spacing:-0.02em; }}
.fl-meta {{ font-size:12px; color:{MUTED}; margin:2px 0 10px; }}
.fl-leg {{ margin:8px 0; }}
.fl-leg-top {{ display:flex; justify-content:space-between; gap:8px; font-size:14px; white-space:nowrap; }}
.fl-leg-top b {{ font-weight:700; }}
.fl-leg-sub {{ font-size:12px; color:{MUTED}; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.fl-why {{ font-size:13px; color:{MUTED}; margin:10px 0; }}
.fl-badge {{ display:inline-block; font-size:13px; font-weight:700; padding:6px 10px; border-radius:10px; }}
.fl-btns {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; margin-top:12px; }}
.fl-btn {{ text-decoration:none !important; text-align:center; white-space:nowrap; font-size:13px; font-weight:700; padding:12px;
  border-radius:14px; background:{SOFT}; color:{TEXT} !important; min-height:44px; box-sizing:border-box; }}
.fl-btn:hover {{ background:#DED2FF; }}
div[data-testid="stForm"] {{ background:{SURFACE}; border:1px solid {LINE}; border-radius:22px; }}
.stButton button, div[data-testid="stFormSubmitButton"] button {{ border-radius:16px; font-weight:800; min-height:48px; }}
</style>
"""

PLANE_SVG = (
    '<svg viewBox="0 0 250 80" width="150" height="48" aria-hidden="true" style="display:block;overflow:visible">'
    '<path d="M34 31 L20 6 Q19 3 23 3 L37 3 Q40 3 42 6 L70 30 Z" fill="#7C5CDB"/>'
    '<path d="M34 42 L12 51 Q9 53 13 53 L27 53 L56 45 Z" fill="#CFC4EE"/>'
    '<path d="M22 40 C22 32 32 28 52 28 L196 28 C216 28 234 33 240 40 C234 47 216 51 196 51 L52 51 '
    'C34 51 22 47 22 40 Z" fill="#FFFFFF" stroke="#D9CFF5" stroke-width="1"/>'
    '<path d="M60 46 L200 46" stroke="#D9CFF5" stroke-width="1"/>'
    + "".join(f'<circle cx="{x}" cy="35.5" r="1.7" fill="#D9CFF5"/>' for x in range(64, 196, 7)) +
    '<path d="M218 33.5 C225 34.5 231 36.5 235.5 39.5 L219 39.5 Q216 36 218 33.5 Z" fill="#231D3A"/>'
    '<path d="M118 47 L96 70 Q94 72 98 72 L106 72 L150 49 Z" fill="#CFC4EE"/>'
    '<path d="M97 71 Q92 70 93 65" stroke="#CFC4EE" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
    '<rect x="112" y="51" width="36" height="13" rx="6.5" fill="#E4DCF7" stroke="#D9CFF5" stroke-width="1"/>'
    '<ellipse cx="146" cy="57.5" rx="2.6" ry="5.6" fill="#7C5CDB" opacity="0.55"/>'
    '</svg>'
)

LOGO_SVG = ('<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M2.5 13.5 L9 12 '
            'L13.5 4.5 L15.5 4.5 L13.5 11.5 L19 10.5 Q22 10.5 21.5 12.5 Q21 13.8 19 13.8 L13.5 13 L15.5 19.5 '
            'L13.5 19.5 L9 13.2 L2.5 14.5 Z" fill="#FFFFFF"/></svg>')


def _cloud(cls: str, x: int, y: int, s: float) -> str:
    return (f'<svg class="fl-cloud {cls}" viewBox="0 0 120 50" width="{int(120*s)}" height="{int(50*s)}" '
            f'aria-hidden="true" style="left:{x}px;top:{y}px"><path d="M18 44 C4 44 2 28 16 26 C16 12 34 8 42 18 '
            'C48 4 74 4 78 20 C92 14 108 24 102 36 C114 38 112 44 100 44 Z" fill="#FFFFFF" opacity="0.9"/></svg>')


def header_html() -> str:
    return (f'<div class="fl-head"><div class="fl-logo">{LOGO_SVG}</div><span class="fl-name">Flyli</span></div>'
            '<div class="fl-sub">Vols directs, au meilleur rapport qualité-prix.</div>')


def sky_html(message: str) -> str:
    """Le ciel animé : avion qui traverse, traînée, nuages qui défilent."""
    return ('<div class="fl-sky">' + _cloud("fl-c3", 300, 18, 0.7) + _cloud("fl-c2", 60, 104, 0.9)
            + _cloud("fl-c1", 230, 92, 0.55) + '<div class="fl-trail"></div>'
            f'<div class="fl-plane"><div class="fl-bob">{PLANE_SVG}</div></div>'
            f'<div class="fl-msg">{esc(message)}</div></div>')


def chips_html(req: SearchRequest, dest_name: str) -> str:
    p = req.passengers
    pax = [f"{p.adults} adulte{'s' if p.adults > 1 else ''}"]
    if p.children:
        pax.append(f"{p.children} enfant{'s' if p.children > 1 else ''}")
    if p.infants:
        pax.append(f"{p.infants} bébé{'s' if p.infants > 1 else ''}")
    origin = "Orly + CDG" if len(req.origins) > 1 else "Orly"
    bags = ["Cabine seule", "1 bagage soute / pers.", "2 bagages soute / pers."][req.checked_bags_per_pax]
    chips = [f"{origin} → {dest_name}",
             f"{combine.fr_day(req.target_date)} ± {req.date_flex} j",
             f"{req.stay_days} jours ± {req.stay_flex}", " · ".join(pax), bags]
    return '<div class="fl-chips">' + "".join(f'<span class="fl-chip">{esc(c)}</span>' for c in chips) + "</div>"


def advice_html(price_advice: str, best_day: str) -> str:
    return (f'<div class="fl-advice"><span class="fl-kicker">Le conseil</span>'
            f'<b>{esc(price_advice)}</b><span>{esc(best_day)}</span></div>')


def google_link(leg: Leg) -> str:
    q = f"Flights from {leg.origin} to {leg.destination} on {leg.day.isoformat()} one way"
    return f"https://www.google.com/travel/flights?q={quote(q)}&hl=fr&curr=EUR"


def booking_url(leg: Leg) -> str:
    site = config.AIRLINE_SITES.get(leg.airline.strip().lower())
    url = site or leg.booking_url or google_link(leg)
    return url if url.startswith("https://") else google_link(leg)


def badge_html(c: Combo) -> str:
    v = c.verification
    if v is not None and v.status == "confirmé":
        return (f'<span class="fl-badge" style="color:{OK};background:{OK_BG}">'
                f'✓ Prix confirmé par une 2ᵉ source ({esc(combine.eur(v.other_price))})</span>')
    if v is not None and v.status == "écart":
        return (f'<span class="fl-badge" style="color:{WARN};background:{WARN_BG}">'
                f'Écart de {esc(combine.eur(abs(v.gap)))} avec la 2ᵉ source — vérifie avant de payer</span>')
    note = f" — {esc(v.note)}" if v is not None and v.note else ""
    return f'<span class="fl-badge" style="color:{MUTED};background:{NEUTRAL_BG}">Non vérifié{note}</span>'


def best_price(c: Combo) -> float:
    v = c.verification
    if v is not None and v.other_price is not None:
        return min(c.total, v.other_price + (c.bag_cost or 0))
    return c.total


def _leg_row(leg: Leg) -> str:
    num = f" · {leg.flight_number}" if leg.flight_number else ""
    word = "Aller" if leg.direction == "aller" else "Retour"
    return (f'<div class="fl-leg"><div class="fl-leg-top"><span>{word} · <b>{esc(combine.fr_day(leg.day))}</b></span>'
            f'<b>{combine.hhmm(leg.departure)} → {combine.hhmm(leg.arrival)}</b></div>'
            f'<div class="fl-leg-sub">{esc(leg.airline)}{esc(num)} · {esc(leg.origin)} → {esc(leg.destination)}</div></div>')


def proposal_html(rank: int, c: Combo) -> str:
    bags = "" if not c.bag_cost else f" · dont {combine.eur(c.bag_cost)} de bagages"
    labels = " · ".join(c.labels)
    btns = "".join(
        f'<a class="fl-btn" href="{esc(booking_url(leg))}" target="_blank" rel="noopener">'
        f'Réserver l\'{"aller" if leg.direction == "aller" else "retour"} ↗</a>'
        for leg in (c.outbound, c.inbound))
    return (f'<div class="fl-card"><div class="fl-top"><span class="fl-pill">{rank} · {esc(labels)}</span>'
            f'<span class="fl-price">{esc(combine.eur(best_price(c)))}</span></div>'
            f'<div class="fl-meta">{c.stay_days} jours sur place · tous voyageurs compris{esc(bags)}</div>'
            + _leg_row(c.outbound) + _leg_row(c.inbound)
            + f'<div class="fl-why">{esc(c.explanation)}</div>{badge_html(c)}'
            f'<div class="fl-btns">{btns}</div></div>')
