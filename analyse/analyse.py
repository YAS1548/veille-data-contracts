"""Résumé extractif et détection des changements incompatibles."""
import re
from collections import Counter
from datetime import date

from nltk.tokenize import PunktSentenceTokenizer, TreebankWordTokenizer


_SEGMENTEUR_PHRASES = PunktSentenceTokenizer()
_SEGMENTEUR_MOTS = TreebankWordTokenizer()
_MOTS_CHANGEMENT = re.compile(
    r"\b(?:breaking|removed|removal|deprecated|deprecation)\b", re.IGNORECASE
)
_VERSION = re.compile(r"(?<![\w.])v?(\d+)\.(\d+)\.(\d+)(?![\w.])", re.IGNORECASE)
_VERSION_AFFICHEE = re.compile(
    r"(?<![\w.])v?\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", re.IGNORECASE
)
_VERSION_MAJEURE = re.compile(r"\bmajor\s+(?:version|release|update)\b", re.IGNORECASE)
AXES = ("schemas", "cicd", "data_mesh", "alertes")
_OUTILS = (
    {
        "nom": "ODCS",
        "lien_officiel": "https://github.com/bitol-io/open-data-contract-standard",
        "depot": "bitol-io/open-data-contract-standard",
    },
    {
        "nom": "DataContract CLI",
        "lien_officiel": "https://datacontract.com/",
        "depot": "datacontract/datacontract-cli",
    },
    {
        "nom": "Schemathesis",
        "lien_officiel": "https://schemathesis.io/",
        "depot": "schemathesis/schemathesis",
    },
    {
        "nom": "JSON Schema",
        "lien_officiel": "https://json-schema.org/",
        "depot": "json-schema-org/json-schema-spec",
    },
    {
        "nom": "Protocol Buffers",
        "lien_officiel": "https://protobuf.dev/",
        "depot": "protocolbuffers/protobuf",
    },
    {
        "nom": "Buf",
        "lien_officiel": "https://buf.build/",
        "depot": "bufbuild/buf",
    },
)


def _resumer(contenu):
    """Choisit au plus trois phrases selon la fréquence des mots du texte."""
    if not isinstance(contenu, str) or not contenu.strip():
        return ""

    phrases = _SEGMENTEUR_PHRASES.tokenize(contenu.strip())
    if not phrases:
        return ""

    mots = [
        mot.casefold()
        for mot in _SEGMENTEUR_MOTS.tokenize(contenu)
        if re.search(r"[a-z]", mot, re.IGNORECASE) and len(mot) > 2
    ]
    frequences = Counter(mots)
    if not frequences:
        return " ".join(phrases[:3])

    scores = []
    for index, phrase in enumerate(phrases):
        tokens = [
            mot.casefold()
            for mot in _SEGMENTEUR_MOTS.tokenize(phrase)
            if re.search(r"[a-z]", mot, re.IGNORECASE) and len(mot) > 2
        ]
        score = sum(frequences[mot] for mot in tokens) / max(len(tokens), 1)
        scores.append((score, index, phrase))

    retenues = sorted(sorted(scores, reverse=True)[:3], key=lambda item: item[1])
    return " ".join(phrase for _, _, phrase in retenues)


def _est_breaking_change(article):
    """Repère les termes incompatibles et les versions sémantiques majeures."""
    texte = " ".join(
        str(article.get(champ) or "")
        for champ in ("titre", "contenu")
    )
    if _MOTS_CHANGEMENT.search(texte) or _VERSION_MAJEURE.search(texte):
        return True

    versions = [tuple(map(int, version)) for version in _VERSION.findall(texte)]
    return len({version[0] for version in versions}) > 1 or any(
        majeure > 0 and mineure == 0 and correctif == 0
        for majeure, mineure, correctif in versions
    )


def analyser(articles):
    """Ajoute un résumé extractif et le statut breaking_change à chaque article."""
    resultat = []
    for article in articles:
        resultat.append({
            **article,
            "resume": _resumer(article.get("contenu")),
            "breaking_change": _est_breaking_change(article),
        })
    return resultat


def calculer_tendances(articles):
    """Compte les articles par axe et par semaine ISO (AAAA-Www)."""
    tendances = {axe: Counter() for axe in AXES}
    for article in articles:
        axe = article.get("axe")
        if axe not in tendances:
            continue
        try:
            jour = date.fromisoformat(article.get("date_publication") or "")
        except (TypeError, ValueError):
            continue
        semaine = jour.isocalendar()
        tendances[axe][f"{semaine.year}-W{semaine.week:02d}"] += 1
    return {
        axe: dict(sorted(comptes.items()))
        for axe, comptes in tendances.items()
    }


def _derniere_release(articles, depot):
    """Renvoie la release collectée la plus récente pour le dépôt exact."""
    correspondances = []
    for index, article in enumerate(articles):
        if article.get("type") != "release":
            continue
        url = str(article.get("url") or "")
        if not re.match(
            rf"^https?://github\.com/{re.escape(depot)}/releases(?:/|$)",
            url,
            re.IGNORECASE,
        ):
            continue
        try:
            jour = date.fromisoformat(article.get("date_publication") or "")
        except (TypeError, ValueError):
            jour = date.min
        correspondances.append((jour, -index, article))
    return max(correspondances)[2] if correspondances else None


def comparatif_outils(articles):
    """Décrit les six technologies sans déduire les informations non vérifiées."""
    comparatif = []
    for outil in _OUTILS:
        release = _derniere_release(articles, outil["depot"])
        version = "à vérifier"
        date_release = "à vérifier"
        lien_release = outil["lien_officiel"]
        if release:
            texte_release = " ".join(
                str(release.get(champ) or "")
                for champ in ("titre", "url")
            )
            trouvee = _VERSION_AFFICHEE.search(texte_release)
            if trouvee:
                version = trouvee.group()
            try:
                date_release = date.fromisoformat(
                    release.get("date_publication") or ""
                ).isoformat()
            except (TypeError, ValueError):
                pass
            lien_release = release.get("url") or outil["lien_officiel"]

        comparatif.append({
            "nom": outil["nom"],
            "type": "à vérifier",
            "licence": "à vérifier",
            "formats_geres": "à vérifier",
            "integration_cicd": "à vérifier",
            "derniere_version": version,
            "date_release": date_release,
            "lien_release": lien_release,
            "lien_officiel": outil["lien_officiel"],
        })
    return comparatif
