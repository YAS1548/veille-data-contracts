"""Tests de la base. À lancer depuis la racine du projet : python -m pytest"""
import pytest

from base import db


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    """Chaque test utilise une base vide, jamais la vraie."""
    monkeypatch.setattr(db, "CHEMIN_BASE", tmp_path / "test.db")


def exemple(**changements):
    article = {
        "titre": "Exemple de release",
        "url": "https://exemple.test/1",
        "source": "github",
        "type": "release",
        "date_publication": "2026-12-26",
        "contenu": "Un champ du schema a ete supprime",
        "score": 4,
        "axe": "cicd",
        "resume": "Un champ a disparu.",
        "breaking_change": True,
    }
    article.update(changements)
    return article


def test_enregistrer_puis_lister():
    db.enregistrer([exemple()])
    articles = db.lister()
    assert len(articles) == 1
    assert articles[0]["titre"] == "Exemple de release"
    assert articles[0]["breaking_change"] is True


def test_pas_de_doublon():
    assert len(db.enregistrer([exemple()])) == 1
    assert db.enregistrer([exemple()]) == []
    assert len(db.lister()) == 1


def test_filtres():
    db.enregistrer([
        exemple(),
        exemple(url="https://exemple.test/2", titre="Guide data mesh", source="rss",
                axe="data_mesh", contenu="Gouvernance", date_publication="2026-11-01"),
    ])
    assert len(db.lister(axe="cicd")) == 1
    assert len(db.lister(source="rss")) == 1
    assert len(db.lister(date="2026-12-01")) == 1
    assert len(db.lister(texte="MESH")) == 1
    assert db.lister(axe="cicd", source="rss") == []
    assert db.lister()[0]["date_publication"] == "2026-12-26"