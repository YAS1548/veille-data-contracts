"""Lance toute la chaîne de veille : py main.py

    collecte -> filtrage -> analyse -> base de données -> alertes

Une partie pas encore livrée par un membre est simplement sautée.
Dès que son fichier arrive dans le projet, elle est utilisée,
sans rien changer ici.
"""
import importlib
from datetime import date, timedelta

from base import db
from diffusion.alertes import envoyer_alertes

# (fichier, fonction, membre responsable)
COLLECTEURS = [
    ("collecte.api", "collecter_api", 2),
    ("collecte.rss", "collecter_rss", 3),
]
FILTRAGE = ("filtrage.filtre", "filtrer", 4)
ANALYSE = ("analyse.analyse", "analyser", 5)

CHAMPS_OBLIGATOIRES = ["titre", "url", "source", "type"]
AXES = ["schemas", "cicd", "data_mesh", "alertes"]

# On n'alerte pas sur les vieux articles, par exemple au premier lancement
JOURS_ALERTE = 14


def charger(module, fonction, membre):
    """Renvoie la fonction d'un membre, ou None si elle n'est pas livrée."""
    try:
        partie = importlib.import_module(module)
    except ModuleNotFoundError as erreur:
        if erreur.name != module:  # il manque une bibliothèque, pas le fichier
            raise SystemExit(
                f"Bibliothèque manquante : {erreur.name}. "
                "Lancez : pip install -r requirements.txt"
            )
        partie = None
    if not hasattr(partie, fonction):
        print(f"En attente du membre {membre} : {fonction}() dans {module}")
        return None
    return getattr(partie, fonction)


def date_valide(texte):
    """Vérifie le format AAAA-MM-JJ."""
    try:
        return date.fromisoformat(texte).isoformat() == texte
    except (TypeError, ValueError):
        return False


def verifier(articles):
    """Garde les articles qui respectent le format commun."""
    valides = []
    for article in articles:
        manquants = [champ for champ in CHAMPS_OBLIGATOIRES if not article.get(champ)]
        if manquants:
            print(f"Article ignoré, il manque {', '.join(manquants)} : {article.get('url')}")
            continue
        if not date_valide(article.get("date_publication")):
            print(f"Date illisible, laissée vide : {article['url']}")
            article["date_publication"] = None
        valides.append(article)
    return valides


def collecter():
    """Réunit toutes les sources. Une source en panne ne bloque pas les autres."""
    articles = []
    for module, fonction, membre in COLLECTEURS:
        collecteur = charger(module, fonction, membre)
        if collecteur is None:
            continue
        try:
            articles += collecteur()
        except Exception as erreur:
            print(f"Erreur dans {fonction}() : {erreur}")
    return verifier(articles)


def lancer_veille():
    """Lance toute la chaîne et renvoie les nouveaux articles."""
    print("--- 1. Collecte")
    articles = collecter()
    print(f"{len(articles)} articles collectés")

    print("--- 2. Filtrage")
    filtrer = charger(*FILTRAGE)
    if filtrer:
        articles = filtrer(articles)
        for article in articles:
            if article.get("axe") not in AXES:
                print(f"Axe inconnu ({article.get('axe')}) : {article['url']}")
        print(f"{len(articles)} articles gardés")

    print("--- 3. Analyse")
    analyser = charger(*ANALYSE)
    if analyser:
        articles = analyser(articles)
        print(f"{len(articles)} articles analysés")

    print("--- 4. Base de données")
    nouveaux = db.enregistrer(articles)
    print(f"{len(nouveaux)} nouveaux articles, {len(db.lister())} au total")

    print("--- 5. Alertes")
    debut = (date.today() - timedelta(days=JOURS_ALERTE)).isoformat()
    envoyer_alertes(db.lister(date=debut))

    if not (filtrer and analyser):
        print("\nAttention : ces articles ne sont pas complètement triés et analysés.")
        print("Quand les membres 4 et 5 auront livré, supprimez veille.db et relancez.")
    return nouveaux


if __name__ == "__main__":
    lancer_veille()