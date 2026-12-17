"""Test de fumée de l'interface : on exécute app.py avec un faux Streamlit
et de fausses sources, comme si l'utilisateur appuyait sur "Chercher"."""
import runpy
import sys
import types
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from flyli.sources.base import SourceResult
from flyli.verify import LegCheck
from helpers import leg

APP = Path(__file__).resolve().parents[1] / "app.py"


class FakeSt(types.ModuleType):
    def __init__(self, secrets, inputs):
        super().__init__("streamlit")
        self.secrets, self.session_state, self.inputs, self.calls = secrets, {}, inputs, []

    def _log(self, name, *a, **k):
        self.calls.append((name, a, k))

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def fn(*a, **k):
            self._log(name, *a, **k)
            label = a[0] if a and isinstance(a[0], str) else ""
            if label and label in self.inputs:
                return self.inputs[label]
            if name in ("form", "spinner", "expander", "container"):
                return self._ctx()
            if name in ("empty", "progress"):
                return self          # placeholder : ses méthodes sont aussi enregistrées
            if name == "columns":
                n = a[0] if isinstance(a[0], int) else len(a[0])
                return [self for _ in range(n)]
            if name == "selectbox":
                return a[1][k.get("index", 0)]
            if name == "radio":
                return a[1][0]
            if name in ("slider",):
                return a[3] if len(a) > 3 else k.get("value")
            if name == "number_input":
                return a[3] if len(a) > 3 else a[1]
            if name == "date_input":
                return k.get("value")
            if name == "checkbox":
                return k.get("value", False)
            if name == "form_submit_button":
                return True
            if name == "text_input":
                return ""
            return None
        return fn

    @contextmanager
    def _ctx(self):
        yield self


def fake_search(self, origin, destination, day, direction, req):
    t = req.target_date
    if direction == "aller" and day == t:
        return SourceResult([leg("aller", (t.year, t.month, t.day), (10, 0), (12, 50), 300,
                                 number="AT 761")], price_level="low")
    if direction == "retour" and (day - t).days == 7:
        return SourceResult([leg("retour", (day.year, day.month, day.day), (14, 0), (18, 50), 280,
                                 number="AT 760")])
    return SourceResult([])


def run_app(monkeypatch, secrets, inputs=None):
    st = FakeSt(secrets, inputs or {})
    monkeypatch.setitem(sys.modules, "streamlit", st)
    monkeypatch.setattr("flyli.sources.fastflights_src.FastFlightsSource.search_one_way", fake_search)
    monkeypatch.setattr("flyli.sources.ignav_src.IgnavSource.check_leg",
                        lambda self, l, r: LegCheck(price=l.price))
    runpy.run_path(str(APP), run_name="__main__")
    return st


def texts(st):
    out = []
    for name, a, k in st.calls:
        out += [str(x) for x in a]
    return "\n".join(out)


def test_app_full_flow(monkeypatch):
    st = run_app(monkeypatch, {"IGNAV_KEY": "x"})
    t = texts(st)
    assert "Prenez : le prix est sous la normale" in t
    assert "Le moins cher" in t
    assert "580 €" in t
    assert "Prix confirmé" in t
    assert 'class="fl-btn"' in t and "royalairmaroc.com" in t     # boutons vers la compagnie
    assert any(n == "dataframe" for n, _, _ in st.calls)
    # animation de l'avion + barre de progression pendant la recherche
    assert "fl-plane" in t and "Décollage" in t and "Atterrissage" in t
    assert any(n == "progress" and k.get("text", "").startswith("Recherche des vols")
               for n, a, k in st.calls)
    assert "@keyframes fl-fly" in t and "#7C5CDB" in t            # thème Lavande
    assert "Le conseil" in t and "Orly → Fès" in t


def test_app_password_blocks(monkeypatch):
    st = run_app(monkeypatch, {"APP_PASSWORD": "secret"})
    t = texts(st)
    assert "Code d'accès" in t
    assert "Chercher" not in t           # le formulaire n'est pas affiché


def test_app_without_second_source(monkeypatch):
    st = run_app(monkeypatch, {})
    assert "Non vérifié" in texts(st)
