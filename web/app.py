"""Interface locale de consultation des articles de veille."""
from datetime import date
from io import BytesIO

from flask import Flask, render_template, request, send_file

from base import db

app = Flask(__name__)

AXES = {
    "schemas": "Spécifications de schémas",
    "cicd": "Pipelines CI/CD",
    "data_mesh": "Data Mesh",
    "alertes": "Alertes de non-conformité",
}
OUTILS = [
    ("ODCS", ("open-data-contract-standard", "odcs")),
    ("DataContract CLI", ("datacontract-cli",)),
    ("Schemathesis", ("schemathesis",)),
    ("JSON Schema", ("json-schema-spec",)),
    ("Protocol Buffers", ("protobuf",)),
    ("Buf", ("bufbuild/buf", "breaking change")),
]


def articles_filtres():
    """Lit les critères de recherche et délègue la requête à la base."""
    axe = request.args.get("axe", "").strip()
    source = request.args.get("source", "").strip()
    depuis = request.args.get("depuis", "").strip()
    texte = request.args.get("q", "").strip()
    # Le module de base attend une date ISO valide; une saisie invalide est ignorée.
    try:
        if depuis:
            date.fromisoformat(depuis)
    except ValueError:
        depuis = ""
    articles = db.lister(axe=axe or None, source=source or None,
                         date=depuis or None, texte=texte or None)
    return articles, {"axe": axe, "source": source, "depuis": depuis, "q": texte}


@app.get("/")
def accueil():
    articles = db.lister()
    par_axe = {axe: sum(a.get("axe") == axe for a in articles) for axe in AXES}
    return render_template("accueil.html", axes=AXES, articles=articles[:5],
                           total=len(articles), par_axe=par_axe,
                           alertes=sum(bool(a.get("breaking_change")) or a.get("axe") == "alertes" for a in articles))


@app.get("/articles")
def page_articles():
    articles, filtres = articles_filtres()
    sources = sorted({a["source"] for a in db.lister() if a.get("source")})
    return render_template("articles.html", articles=articles, filtres=filtres,
                           axes=AXES, sources=sources)


@app.get("/comparatif")
def comparatif():
    articles = db.lister()
    outils = []
    for nom, mots in OUTILS:
        correspondances = [a for a in articles if any(
            mot.casefold() in (a.get("titre", "") + " " + a.get("url", "")).casefold()
            for mot in mots
        )]
        outils.append({"nom": nom, "article": correspondances[0] if correspondances else None})
    return render_template("comparatif.html", outils=outils)


@app.get("/alertes")
def page_alertes():
    articles = [a for a in db.lister() if a.get("breaking_change") or a.get("axe") == "alertes"]
    return render_template("alertes.html", articles=articles, axes=AXES)


@app.get("/rapport.html")
def rapport():
    articles = db.lister()
    par_axe = {nom: sum(a.get("axe") == axe for a in articles) for axe, nom in AXES.items()}
    contenu = render_template("rapport.html", articles=articles, par_axe=par_axe,
                              total=len(articles), date_rapport=date.today().isoformat())
    fichier = BytesIO(contenu.encode("utf-8"))
    return send_file(fichier, mimetype="text/html; charset=utf-8",
                     as_attachment=True, download_name="rapport-veille-data-contracts.html")


if __name__ == "__main__":
    app.run(debug=False)
