"""Mesure de la qualité du tri (précision et rappel).

python -m filtrage.evaluation exporter   -> crée a_classer.csv (100 articles)
python -m filtrage.evaluation mesurer    -> compare avec vos réponses
"""
import csv
import json
import random
import sys

from filtrage.filtre import SEUIL, calculer_scores

FICHIER_CSV = "filtrage/a_classer.csv"
FICHIER_JSON = "filtrage/echantillon.json"


def echantillonner(articles, nombre):
    """Moitié d'articles gardés, moitié de rejetés, mélangés.

    Au hasard, on aurait très peu d'articles utiles. Le poids indique combien
    d'articles réels représente chaque article choisi.
    """
    random.seed(42)
    gardes = [a for a in articles if calculer_scores(a)[0] >= SEUIL]
    rejetes = [a for a in articles if calculer_scores(a)[0] < SEUIL]
    n_gardes = min(len(gardes), nombre - min(len(rejetes), nombre // 2))
    n_rejetes = min(len(rejetes), nombre - n_gardes)

    echantillon = []
    for groupe, n in ((gardes, n_gardes), (rejetes, n_rejetes)):
        for a in random.sample(groupe, n):
            echantillon.append({**a, "poids": len(groupe) / n})
    random.shuffle(echantillon)
    return echantillon


def exporter(nombre=100):
    # Articles bruts, AVANT filtrage : sinon on ne peut pas mesurer le rappel
    from collecte.api import collecter_api
    from collecte.rss import collecter_rss

    articles = collecter_api() + collecter_rss()
    articles = list({a["url"]: a for a in articles}.values())
    echantillon = echantillonner(articles, nombre)

    with open(FICHIER_JSON, "w", encoding="utf-8") as f:
        json.dump(echantillon, f, ensure_ascii=False, default=str)

    with open(FICHIER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["url", "titre", "extrait", "pertinent", "axe"])
        for a in echantillon:
            w.writerow([a["url"], a["titre"], (a.get("contenu") or "")[:500], "", ""])
    print(f"{len(echantillon)} articles dans {FICHIER_CSV}")


def indicateurs(resultats):
    """resultats = liste de (vrai : bool, predit : bool, poids)."""
    vp = sum(w for v, p, w in resultats if v and p)
    fp = sum(w for v, p, w in resultats if not v and p)
    fn = sum(w for v, p, w in resultats if v and not p)
    precision = vp / (vp + fp) if vp + fp else 0.0
    rappel = vp / (vp + fn) if vp + fn else 0.0
    f1 = 2 * precision * rappel / (precision + rappel) if precision + rappel else 0.0
    return precision, rappel, f1


def mesurer():
    with open(FICHIER_JSON, encoding="utf-8") as f:
        articles = {a["url"]: a for a in json.load(f)}
    with open(FICHIER_CSV, encoding="utf-8-sig", newline="") as f:
        lignes = [l for l in csv.DictReader(f, delimiter=";") if l["pertinent"].strip()]
    if not lignes:
        print("Remplissez d'abord la colonne 'pertinent' (oui / non).")
        return

    donnees = []  # (titre, vrai, axe_vrai, score, axe_predit, poids)
    for l in lignes:
        score, points = calculer_scores(articles[l["url"]])
        vrai = l["pertinent"].strip().lower() == "oui"
        donnees.append((l["titre"], vrai, l["axe"].strip().lower(),
                        score, max(points, key=points.get),
                        articles[l["url"]].get("poids", 1)))

    print(f"Articles classés à la main : {len(donnees)}\n")
    print("seuil  précision  rappel  F1")
    for seuil in range(1, 9):
        p, r, f1 = indicateurs([(d[1], d[3] >= seuil, d[5]) for d in donnees])
        print(f"{seuil:>5}  {p:>9.0%}  {r:>6.0%}  {f1:.2f}")

    bons = [d for d in donnees if d[1] and d[3] >= SEUIL and d[2]]
    if bons:
        justes = sum(1 for d in bons if d[2] == d[4])
        print(f"\nAxe correct : {justes}/{len(bons)}")

    print(f"\nErreurs avec le seuil {SEUIL} :")
    for titre, vrai, _, score, _, _ in donnees:
        if vrai != (score >= SEUIL):
            genre = "oublié" if vrai else "gardé à tort"
            print(f"- [{genre}] (score {score}) {titre}")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action == "exporter":
        exporter()
    elif action == "mesurer":
        mesurer()
    else:
        print(__doc__)
