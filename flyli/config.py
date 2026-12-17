"""Réglages de Flyli. Tout ce qui peut changer se modifie ici, sans toucher au reste."""

DESTINATIONS = {
    "Fès": "FEZ",
    "Tanger": "TNG",
    "Casablanca": "CMN",
    "Rabat": "RBA",
}

ORIGINS = {
    "Orly": "ORY",
    "Charles de Gaulle": "CDG",
}

# Horaires pénibles (heure locale) — validé dans la spec
EARLY_DEPARTURE_HOUR = 7      # départ avant 7h00
LATE_ARRIVAL_HOUR = 23        # arrivée à 23h00 ou après (ou le lendemain)

# Valeur, en euros, qu'on donne à un horaire pénible pour classer en "qualité-prix".
# Exemple : un vol à 6h coûte "virtuellement" 40 € de plus dans le classement.
PAINFUL_PENALTY_EUR = 40.0

# Préférence Orly : un vol depuis CDG doit être au moins aussi intéressant
# qu'Orly + ce montant pour passer devant dans le classement.
CDG_PENALTY_EUR = 25.0

# Nombre de propositions affichées
N_PROPOSALS = 5

# Limites de souplesse (au-delà, trop de requêtes)
MAX_DATE_FLEX = 7
MAX_STAY_FLEX = 3

# Contrôle Ignav : tolérance pour dire "prix confirmé"
VERIFY_TOLERANCE_EUR = 5.0
VERIFY_TOLERANCE_PCT = 0.02
# Plafond de requêtes Ignav par recherche (le crédit gratuit est de 1 000 au total)
IGNAV_MAX_REQUESTS_PER_SEARCH = 10

# Sites des compagnies (bouton "Réserver sur le site de la compagnie")
AIRLINE_SITES = {
    "royal air maroc": "https://www.royalairmaroc.com/fr-fr",
    "transavia": "https://www.transavia.com/fr-FR/accueil/",
    "transavia france": "https://www.transavia.com/fr-FR/accueil/",
    "air arabia": "https://www.airarabia.com/fr",
    "air arabia maroc": "https://www.airarabia.com/fr",
    "air france": "https://wwws.airfrance.fr/",
    "easyjet": "https://www.easyjet.com/fr",
    "ryanair": "https://www.ryanair.com/fr/fr",
    "vueling": "https://www.vueling.com/fr",
}

# Tarif d'un bagage en soute, en euros, par bagage, par passager et par trajet simple.
# None = inconnu : l'appli affiche "tarif à vérifier" au lieu d'inventer un prix.
# À remplir/vérifier sur le site de chaque compagnie (tous les 3 mois).
BAGGAGE_FEE_EUR = {
    "royal air maroc": None,
    "transavia": None,
    "transavia france": None,
    "air arabia": None,
    "air arabia maroc": None,
    "air france": None,
    "easyjet": None,
    "ryanair": None,
    "vueling": None,
}
