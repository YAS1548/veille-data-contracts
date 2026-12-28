"""Tests de l'intégration, avec de fausses parties à la place du réseau."""
from datetime import date
from types import SimpleNamespace

import pytest

import main
from base import db


def article(numero, **changements):
    base = {
        "titre": f"Article {numero}", "url": f"https://exemple.test/{numero}",
        "source": "github", "type": "release",
        "date_publication": date.today().isoformat(), "contenu": "Texte",
    }
    base.update(changements)
    return base


@pytest.fixture
def projet(tmp_path, monkeypatch):
    """Faux projet : on y ajoute les parties livrées une par une."""
    monkeypatch.setattr(db, "CHEMIN_BASE", tmp_path / "test.db")
    parties = {}

    def importer(module):
        if module not in parties:
            raise ModuleNotFoundError(name=module)
        return parties[module]

    monkeypatch.setattr(main.importlib, "import_module", importer)
    alertes = []
    monkeypatch.setattr(main, "envoyer_alertes", alertes.append)
    return SimpleNamespace(parties=parties, alertes=alertes)


def filtrer(articles):
    return [dict(a, score=4, axe="cicd") for a in articles if "2" not in a["titre"]]


def analyser(articles):
    return [dict(a, resume="Résumé", breaking_change=True) for a in articles]


def test_chaine_complete(projet):
    projet.parties["collecte.api"] = SimpleNamespace(collecter_api=lambda: [article(1), article(2)])
    projet.parties["collecte.rss"] = SimpleNamespace(collecter_rss=lambda: [article(3, source="rss")])
    projet.parties["filtrage.filtre"] = SimpleNamespace(filtrer=filtrer)
    projet.parties["analyse.analyse"] = SimpleNamespace(analyser=analyser)

    assert len(main.lancer_veille()) == 2
    assert main.lancer_veille() == []  # deuxième passage : aucun doublon
    enregistre = db.lister(source="rss")[0]
    assert enregistre["axe"] == "cicd"
    assert enregistre["resume"] == "Résumé"
    assert enregistre["breaking_change"] is True
    assert len(projet.alertes[0]) == 2


def test_parties_manquantes(projet, capsys):
    projet.parties["collecte.api"] = SimpleNamespace(collecter_api=lambda: [article(1)])
    assert len(main.lancer_veille()) == 1
    sortie = capsys.readouterr().out
    assert "En attente du membre 3" in sortie
    assert "En attente du membre 4" in sortie


def test_source_en_panne(projet):
    def panne():
        raise RuntimeError("site indisponible")

    projet.parties["collecte.api"] = SimpleNamespace(collecter_api=panne)
    projet.parties["collecte.rss"] = SimpleNamespace(collecter_rss=lambda: [article(1)])
    assert len(main.lancer_veille()) == 1


def test_format_invalide(projet):
    projet.parties["collecte.api"] = SimpleNamespace(collecter_api=lambda: [
        article(1, titre=""), article(2, date_publication="28 décembre"), article(3),
    ])
    assert len(main.lancer_veille()) == 2
    dates = {a["titre"]: a["date_publication"] for a in db.lister()}
    assert dates["Article 2"] is None


def test_vieux_articles_sans_alerte(projet):
    projet.parties["collecte.api"] = SimpleNamespace(
        collecter_api=lambda: [article(1, date_publication="2020-01-01")])
    main.lancer_veille()
    assert projet.alertes == [[]]