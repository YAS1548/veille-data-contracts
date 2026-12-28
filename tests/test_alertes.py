"""Tests des alertes. Aucun vrai e-mail n'est envoyé."""
import smtplib

import pytest

from base import db
from diffusion import alertes


@pytest.fixture(autouse=True)
def preparer(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "CHEMIN_BASE", tmp_path / "test.db")
    monkeypatch.setenv("EMAIL_EXPEDITEUR", "envoi@exemple.test")
    monkeypatch.setenv("EMAIL_MOT_DE_PASSE", "abcd efgh")
    monkeypatch.setenv("EMAIL_DESTINATAIRES", "a@exemple.test, b@exemple.test")


@pytest.fixture
def envois(monkeypatch):
    """Remplace l'envoi réel par une simple liste."""
    liste = []
    monkeypatch.setattr(alertes, "envoyer_email", lambda *valeurs: liste.append(valeurs))
    return liste


def article(numero, **changements):
    base = {
        "titre": f"Article {numero}", "url": f"https://exemple.test/{numero}",
        "source": "github", "type": "release", "date_publication": "2026-12-28",
        "contenu": "", "score": 3, "axe": "schemas", "resume": "Un résumé.",
        "breaking_change": False,
    }
    base.update(changements)
    return base


def test_choix_des_alertes(envois):
    alertes.envoyer_alertes([
        article(1),
        article(2, breaking_change=True),
        article(3, axe="alertes"),
    ])
    assert len(envois) == 1  # un seul e-mail pour toutes les alertes
    sujet, texte, _ = envois[0]
    assert "2 alerte(s)" in sujet
    assert "[BREAKING CHANGE] Article 2" in texte
    assert "[NOUVEAUTÉ] Article 3" in texte
    assert "Article 1" not in texte


def test_jamais_deux_fois(envois):
    alertes.envoyer_alertes([article(1, breaking_change=True)])
    alertes.envoyer_alertes([article(1, breaking_change=True)])
    assert len(envois) == 1


def test_echec_puis_nouvel_essai(monkeypatch):
    def panne(*valeurs):
        raise OSError("réseau coupé")

    monkeypatch.setattr(alertes, "envoyer_email", panne)
    alertes.envoyer_alertes([article(1, breaking_change=True)])
    assert db.urls_deja_alertees() == set()

    liste = []
    monkeypatch.setattr(alertes, "envoyer_email", lambda *valeurs: liste.append(valeurs))
    alertes.envoyer_alertes([article(1, breaking_change=True)])
    assert len(liste) == 1


def test_sans_reglages(envois, monkeypatch):
    monkeypatch.setenv("EMAIL_MOT_DE_PASSE", "")
    alertes.envoyer_alertes([article(1, breaking_change=True)])
    assert envois == []
    assert db.urls_deja_alertees() == set()


def test_contenu_de_l_email(monkeypatch):
    recus = {}

    class FauxServeur:
        def __init__(self, serveur, port, timeout):
            recus["serveur"] = (serveur, port)

        def __enter__(self):
            return self

        def __exit__(self, *erreur):
            return False

        def login(self, adresse, mot_de_passe):
            recus["connexion"] = (adresse, mot_de_passe)

        def send_message(self, message):
            recus["message"] = message

    monkeypatch.delenv("EMAIL_SERVEUR", raising=False)
    monkeypatch.delenv("EMAIL_PORT", raising=False)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FauxServeur)
    alertes.envoyer_alertes([article(1, breaking_change=True)])
    assert recus["serveur"] == ("smtp.gmail.com", 465)
    assert recus["connexion"] == ("envoi@exemple.test", "abcdefgh")
    assert recus["message"]["To"] == "a@exemple.test, b@exemple.test"
    assert "Un résumé." in recus["message"].get_content()