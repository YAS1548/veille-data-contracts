"""Tests des pages Flask avec une base SQLite temporaire."""
import pytest
from pathlib import Path

from base import db
from web.app import app


@pytest.fixture
def client(monkeypatch):
    chemin_base = Path(__file__).resolve().parent / "web-test.db"
    chemin_base.unlink(missing_ok=True)
    monkeypatch.setattr(db, "CHEMIN_BASE", chemin_base)
    app.config.update(TESTING=True)
    try:
        with app.test_client() as test_client:
            yield test_client
    finally:
        chemin_base.unlink(missing_ok=True)


def article(url="https://example.test/datacontract-cli", **changes):
    resultat = {
        "titre": "datacontract-cli : nouvelle version",
        "url": url,
        "source": "github",
        "type": "release",
        "date_publication": "2026-12-30",
        "contenu": "Breaking change pour les contrats de données.",
        "score": 4,
        "axe": "cicd",
        "resume": "Une nouvelle version est disponible.",
        "breaking_change": False,
    }
    resultat.update(changes)
    return resultat


def test_pages_principales_sans_article(client):
    for chemin in ("/", "/articles", "/comparatif", "/alertes"):
        reponse = client.get(chemin)
        assert reponse.status_code == 200
        assert "Veille Data Contracts" in reponse.get_data(as_text=True)


def test_recherche_et_filtres_articles(client):
    db.enregistrer([
        article(),
        article(url="https://example.test/mesh", titre="Data Mesh", axe="data_mesh",
                source="rss", date_publication="2026-12-20", contenu="Gouvernance"),
    ])

    reponse = client.get("/articles?q=datacontract&axe=cicd&source=github&depuis=2026-12-25")
    texte = reponse.get_data(as_text=True)
    assert reponse.status_code == 200
    assert "datacontract-cli : nouvelle version" in texte
    assert ">Data Mesh</a>" not in texte
    assert "1 résultat(s)" in texte


def test_date_invalide_est_ignoree(client):
    db.enregistrer([article()])
    reponse = client.get("/articles?depuis=pas-une-date")
    assert reponse.status_code == 200
    assert "datacontract-cli : nouvelle version" in reponse.get_data(as_text=True)


def test_comparatif_affiche_les_outils_et_publications(client):
    db.enregistrer([article()])
    texte = client.get("/comparatif").get_data(as_text=True)
    assert "DataContract CLI" in texte
    assert "datacontract-cli : nouvelle version" in texte
    assert "Aucune publication repérée dans la base" in texte


def test_alertes_et_export_du_rapport(client):
    db.enregistrer([
        article(url="https://example.test/breaking", titre="Changement incompatible",
                breaking_change=True),
        article(url="https://example.test/normal", titre="Publication normale",
                axe="schemas", breaking_change=False),
    ])

    alertes = client.get("/alertes").get_data(as_text=True)
    assert "Changement incompatible" in alertes
    assert "Publication normale" not in alertes

    rapport = client.get("/rapport.html")
    assert rapport.status_code == 200
    assert rapport.mimetype == "text/html"
    assert "attachment" in rapport.headers["Content-Disposition"]
    contenu = rapport.get_data(as_text=True)
    assert "Rapport de veille Data Contracts" in contenu
    assert "Changement incompatible" in contenu
    assert "Publication normale" in contenu
