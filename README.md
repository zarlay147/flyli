# ✈️ Flyli

Trouver la meilleure combinaison de **vols directs** (aller + retour) au meilleur **rapport qualité-prix** :
coût total réel (famille + bagages) et horaires.

## Ce que fait la V1

- Une destination au Maroc par recherche (Fès, Tanger, Casablanca, Rabat), départ **Orly** (CDG en option).
- Une date d'aller ± N jours, une durée de séjour ± N jours, voyageurs et bagages au choix.
- Aller et retour cherchés séparément : l'appli peut combiner deux compagnies.
- **5 propositions** classées, avec une explication en une phrase :
  le moins cher, meilleur compromis, meilleurs horaires, 1 seul billet, autre date.
- **Double contrôle** des 5 propositions avec une 2ᵉ source indépendante (Ignav) : ✅ confirmé, ⚠️ écart, ⚪ non vérifié.
- Conseil du meilleur jour, niveau du prix (bas / normal / élevé), calendrier des prix, lien vers chaque compagnie.
- La recherche ne se lance **que quand on appuie sur « Chercher »**.

## Sources de prix (100 % gratuit)

| Source | Rôle | Limite gratuite |
| --- | --- | --- |
| fast-flights (Google Flights) | Source principale | Aucune, mais peut être bloquée par Google |
| SerpApi (Google Flights) | Secours automatique + niveau du prix | 250 recherches / mois |
| Ignav | Contrôle des 5 propositions | 1 000 requêtes au total, sans carte bancaire |

⚠️ Ne jamais enregistrer de carte bancaire chez SerpApi ou Ignav : c'est ce qui garantit la gratuité.

## Mise en ligne (Streamlit Community Cloud)

1. share.streamlit.io → **Create app** → dépôt `zarlay147/flyli`, branche `main`, fichier `app.py`.
2. **Advanced settings → Secrets** : coller le contenu de `.streamlit/secrets.toml.example` avec les vraies valeurs.
3. **Deploy**, puis ajouter le lien à l'écran d'accueil du téléphone.

## Réglages

Tout se règle dans `flyli/config.py` : horaires pénibles (avant 7h / après 23h), poids d'un horaire pénible
dans le classement, préférence Orly, **tarifs bagages par compagnie** (à compléter : `None` = « tarif à vérifier »).

## Tests

```bash
pip install -r requirements.txt pytest
python -m pytest -q
```
