"""Membre 4 : filtrage et classification des articles."""
import re

POIDS_TITRE = 3
POIDS_TEXTE = 1
SEUIL = 3

# Mots-clés par axe. En cas d'égalité, le premier axe de la liste gagne.
MOTS_CLES = {
    "schemas": [
        "data contract", "odcs", "open data contract", "opendatacontract",
        "json schema", "protobuf", "protocol buffers", "datacontract cli",
    ],
    "cicd": [
        "breaking change", "schema compatibility", "schema validation",
        "schemathesis", "backward compatibility", "schema evolution",
    ],
    "data_mesh": [
        "data mesh", "data product", "domain ownership", "data governance",
        "data mesh manager",
    ],
    "alertes": [
        "data reliability", "schema drift", "new tool", "gable", "entropy data",
    ],
}

# Trop vagues pour compter seuls : il faut un autre mot-clé dans l'article
MOTS_FAIBLES = {"new tool"}

# Si un de ces mots apparaît, "gable" parle d'autre chose (toit, personne...)
MOTS_EXCLUS_GABLE = [
    "roof", "gable end", "gable wall", "attic", "architecture house",
    "clark gable", "toiture", "pignon",
]

# Les releases des dépôts surveillés sont utiles même avec un titre "v1.2.0"
DEPOTS_SURVEILLES = {
    "bitol-io/open-data-contract-standard": "schemas",
    "datacontract/datacontract-cli": "schemas",
    "json-schema-org/json-schema-spec": "schemas",
    "protocolbuffers/protobuf": "schemas",
    "schemathesis/schemathesis": "cicd",
    "bufbuild/buf": "cicd",
}

# Blogs officiels des outils surveillés (le membre 3 les récupère) : utiles d'office
SITES_SURVEILLES = ("entropy-data.com/news/",)


def normaliser(texte):
    """Minuscules, tirets remplacés par des espaces."""
    texte = (texte or "").lower()
    texte = re.sub(r"[-_]", " ", texte)
    return re.sub(r"\s+", " ", texte)


def contient(texte, mot):
    """Cherche le mot entier (pluriel accepté) dans un texte normalisé."""
    return re.search(rf"\b{re.escape(mot)}(s|es)?\b", texte) is not None


def depot_surveille(url):
    """Renvoie l'axe si l'URL appartient à un dépôt surveillé, sinon None."""
    url = (url or "").lower()
    for depot, axe in DEPOTS_SURVEILLES.items():
        # le "/" évite de confondre bufbuild/buf avec bufbuild/buf-autre
        if f"github.com/{depot}/" in url + "/":
            return axe
    return None


def calculer_scores(article):
    """Renvoie (score total, points par axe)."""
    titre = normaliser(article.get("titre"))
    # "Gable Blog | ..." est le nom du site, pas le sujet de l'article
    titre = re.sub(r"^gable blog \|\s*", "", titre)
    texte = normaliser(article.get("contenu"))
    gable_exclu = any(contient(titre + " " + texte, m) for m in MOTS_EXCLUS_GABLE)

    points = {axe: 0 for axe in MOTS_CLES}
    faibles = {axe: 0 for axe in MOTS_CLES}
    for axe, mots in MOTS_CLES.items():
        for mot in mots:
            if mot == "gable" and gable_exclu:
                continue
            p = 0
            if contient(titre, mot):
                p += POIDS_TITRE
            if contient(texte, mot):
                p += POIDS_TEXTE
            if mot in MOTS_FAIBLES:
                faibles[axe] += p
            else:
                points[axe] += p

    if any(points.values()):
        for axe in points:
            points[axe] += faibles[axe]

    if article.get("type") == "release":
        axe_depot = depot_surveille(article.get("url"))
        if axe_depot:
            points[axe_depot] += SEUIL

    if any(site in (article.get("url") or "").lower() for site in SITES_SURVEILLES):
        points["alertes"] += SEUIL

    return sum(points.values()), points


def filtrer(articles, seuil=SEUIL):
    """Garde les articles pertinents et ajoute les champs score et axe."""
    gardes = []
    for article in articles:
        score, points = calculer_scores(article)
        if score >= seuil:
            axe = max(points, key=points.get)
            gardes.append({**article, "score": score, "axe": axe})
    return gardes