"""Flyli — interface mobile (Streamlit).

Lancer en local :  streamlit run app.py
"""
from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import quote

import streamlit as st

from flyli import combine, config
from flyli.dates import estimated_requests
from flyli.engine import run_search
from flyli.models import Leg, Passengers, SearchRequest
from flyli.sources.fastflights_src import FastFlightsSource
from flyli.sources.ignav_src import IgnavSource
from flyli.sources.serpapi_src import SerpApiSource

st.set_page_config(page_title="Flyli", page_icon="✈️", layout="centered")


def secret(name: str, default: str = "") -> str:
    try:
        return str(st.secrets.get(name, default))
    except Exception:  # pas de fichier de secrets en local
        return default


# ---------- Code d'accès ----------

def access_ok() -> bool:
    code = secret("APP_PASSWORD")
    if not code:
        return True
    if st.session_state.get("ok"):
        return True
    typed = st.text_input("Code d'accès", type="password")
    if typed:
        if typed == code:
            st.session_state["ok"] = True
            st.rerun()
        st.error("Code incorrect.")
    return False


# ---------- Sources ----------

def build_sources():
    order = [s.strip() for s in secret("SOURCE_ORDER", "fast_flights,serpapi").split(",") if s.strip()]
    available = {"fast_flights": FastFlightsSource()}
    if secret("SERPAPI_KEY"):
        available["serpapi"] = SerpApiSource(secret("SERPAPI_KEY"))
    if secret("IGNAV_KEY") and secret("IGNAV_AS_SOURCE", "false").lower() == "true":
        available["ignav"] = IgnavSource(secret("IGNAV_KEY"))
    sources = [available[n] for n in order if n in available]
    verifier = IgnavSource(secret("IGNAV_KEY")) if secret("IGNAV_KEY") else None
    return sources, verifier


# ---------- Affichage ----------

def google_link(leg: Leg) -> str:
    q = f"Flights from {leg.origin} to {leg.destination} on {leg.day.isoformat()} one way"
    return f"https://www.google.com/travel/flights?q={quote(q)}&hl=fr&curr=EUR"


def leg_line(leg: Leg) -> str:
    num = f" {leg.flight_number}" if leg.flight_number else ""
    return (f"**{combine.fr_day(leg.day)}** · {combine.hhmm(leg.departure)} → "
            f"{combine.hhmm(leg.arrival)} · {leg.origin}→{leg.destination} · "
            f"{leg.airline}{num} · {combine.eur(leg.price)}")


def badge(c) -> str:
    v = c.verification
    if v is None or v.status == "non vérifié":
        return "⚪ Non vérifié" + (f" — {v.note}" if v and v.note else "")
    if v.status == "confirmé":
        return f"✅ Prix confirmé par une 2ᵉ source ({combine.eur(v.other_price)})"
    return (f"⚠️ Écart de {combine.eur(abs(v.gap))} avec la 2ᵉ source "
            f"({combine.eur(v.other_price)}) — {v.note}")


def show_proposal(rank: int, c) -> None:
    with st.container(border=True):
        st.markdown(f"### {rank}. {' · '.join(c.labels)}")
        best = c.total
        if c.verification and c.verification.other_price is not None:
            best = min(c.total, c.verification.other_price + (c.bag_cost or 0))
        bags = ("" if c.bag_cost is None or c.bag_cost == 0 else f" (dont {combine.eur(c.bag_cost)} de bagages)")
        st.markdown(f"## {combine.eur(best)}{bags}")
        st.caption(f"{c.stay_days} jours sur place · tous voyageurs compris")
        st.markdown("🛫 " + leg_line(c.outbound))
        st.markdown("🛬 " + leg_line(c.inbound))
        st.info(c.explanation)
        st.caption(badge(c))
        cols = st.columns(2)
        for col, leg in zip(cols, (c.outbound, c.inbound)):
            site = config.AIRLINE_SITES.get(leg.airline.strip().lower())
            url = site or leg.booking_url or google_link(leg)
            label = f"{'Aller' if leg.direction == 'aller' else 'Retour'} : {leg.airline}"
            col.link_button(label, url, width="stretch")


def show_calendar(outcome) -> None:
    if not outcome.calendar:
        return
    import pandas as pd
    rows = [{"Aller": combine.fr_day(o), "Retour": combine.fr_day(i), "Prix": p, "_o": o, "_i": i}
            for (o, i), p in outcome.calendar.items()]
    df = pd.DataFrame(rows).sort_values(["_o", "_i"])
    grid = df.pivot_table(index="Aller", columns="Retour", values="Prix", aggfunc="min", sort=False)
    low = grid.min().min()
    shown = grid.apply(lambda col: col.map(
        lambda v: "" if pd.isna(v) else ("★ " if v == low else "") + combine.eur(v)))
    st.dataframe(shown, width="stretch")
    st.caption("★ = la combinaison la moins chère.")


# ---------- Page ----------

st.title("✈️ Flyli")
st.caption("Vols directs, meilleur rapport qualité-prix.")

if access_ok():
    with st.form("search"):
        dest_name = st.selectbox("Destination", list(config.DESTINATIONS), index=0)
        with_cdg = st.checkbox("Inclure Charles de Gaulle (Orly reste prioritaire)", value=False)
        target = st.date_input("Date d'aller souhaitée", value=date.today() + timedelta(days=40),
                               min_value=date.today() + timedelta(days=1), format="DD/MM/YYYY")
        flex = st.slider("Souplesse sur l'aller (± jours)", 0, config.MAX_DATE_FLEX, 3)
        c1, c2 = st.columns(2)
        stay = c1.number_input("Durée du séjour (jours)", 1, 60, 7)
        stay_flex = c2.slider("Souplesse durée (± jours)", 0, config.MAX_STAY_FLEX, 2)
        c1, c2, c3 = st.columns(3)
        adults = c1.number_input("Adultes", 1, 9, 1)
        children = c2.number_input("Enfants (2-11 ans)", 0, 8, 0)
        infants = c3.number_input("Bébés (- 2 ans)", 0, 4, 0)
        bags = st.radio("Bagages", ["Cabine seule", "1 en soute / pers.", "2 en soute / pers."],
                        horizontal=True)
        submitted = st.form_submit_button("🔎 Chercher", type="primary", width="stretch")

    req = SearchRequest(
        destination=config.DESTINATIONS[dest_name],
        origins=("ORY", "CDG") if with_cdg else ("ORY",),
        target_date=target, date_flex=int(flex), stay_days=int(stay), stay_flex=int(stay_flex),
        passengers=Passengers(int(adults), int(children), int(infants)),
        checked_bags_per_pax=["Cabine seule", "1 en soute / pers.", "2 en soute / pers."].index(bags),
    )
    st.caption(f"Cette recherche interrogera environ {estimated_requests(req)} dates de vol.")

    if submitted:
        sources, verifier = build_sources()
        with st.spinner("Recherche des vols en cours… (jusqu'à 2 minutes)"):
            outcome = run_search(req, sources, verifier)
        st.session_state["outcome"] = outcome

    outcome = st.session_state.get("outcome")
    if outcome is not None:
        st.subheader("Le conseil")
        st.markdown(f"**Niveau du prix : {outcome.price_level}.** {outcome.price_advice}")
        st.markdown(f"📅 {outcome.best_day}")
        if not outcome.proposals:
            st.warning("Aucune combinaison trouvée. Élargis la souplesse ou change de dates.")
        for rank, c in enumerate(outcome.proposals, start=1):
            show_proposal(rank, c)
        with st.expander("📅 Calendrier des prix (aller × retour)"):
            show_calendar(outcome)
        with st.expander("Détails techniques"):
            st.write("Sources utilisées :", outcome.sources_used or "aucune")
            st.write(f"Contrôles 2ᵉ source utilisés : {outcome.verify_requests}")
            st.write(f"Combinaisons étudiées : {len(outcome.combos)}")
            if outcome.errors:
                st.write("Incidents :")
                for e in outcome.errors[:30]:
                    st.caption(e)
