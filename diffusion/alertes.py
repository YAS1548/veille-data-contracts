"""Alertes par e-mail

Les réglages sont dans le fichier .env, jamais dans le code :
    EMAIL_EXPEDITEUR=adresse@gmail.com
    EMAIL_MOT_DE_PASSE=mot_de_passe_d_application
    EMAIL_DESTINATAIRES=personne1@gmail.com,personne2@gmail.com

Pour envoyer un e-mail de test : python -m diffusion.alertes
"""
import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

from base import db

load_dotenv()


def est_une_alerte(article):
    """Une alerte = un breaking change, ou un article de l'axe alertes."""
    return bool(article.get("breaking_change")) or article.get("axe") == "alertes"


def lire_reglages():
    """Lit les réglages du fichier .env. Renvoie None s'il en manque un."""
    expediteur = os.getenv("EMAIL_EXPEDITEUR", "").strip()
    # Google affiche le mot de passe d'application avec des espaces
    mot_de_passe = os.getenv("EMAIL_MOT_DE_PASSE", "").replace(" ", "")
    destinataires = [
        adresse.strip()
        for adresse in os.getenv("EMAIL_DESTINATAIRES", "").split(",")
        if adresse.strip()
    ]
    if not (expediteur and mot_de_passe and destinataires):
        return None
    return {
        "expediteur": expediteur,
        "mot_de_passe": mot_de_passe,
        "destinataires": destinataires,
        "serveur": os.getenv("EMAIL_SERVEUR", "smtp.gmail.com"),
        "port": int(os.getenv("EMAIL_PORT", "465")),
    }


def ecrire_message(articles):
    """Écrit le texte de l'e-mail."""
    lignes = ["Nouvelles alertes de la veille sur les data contracts :", ""]
    for article in articles:
        nature = "BREAKING CHANGE" if article.get("breaking_change") else "NOUVEAUTÉ"
        lignes.append(f"[{nature}] {article['titre']}")
        lignes.append(f"Source : {article['source']}, {article.get('date_publication') or 'sans date'}")
        if article.get("resume"):
            lignes.append(article["resume"])
        lignes.append(article["url"])
        lignes.append("")
    return "\n".join(lignes)


def envoyer_email(sujet, texte, reglages):
    """Envoie un e-mail avec une connexion chiffrée (SSL)."""
    message = EmailMessage()
    message["Subject"] = sujet
    message["From"] = reglages["expediteur"]
    message["To"] = ", ".join(reglages["destinataires"])
    message.set_content(texte)
    with smtplib.SMTP_SSL(reglages["serveur"], reglages["port"], timeout=30) as serveur:
        serveur.login(reglages["expediteur"], reglages["mot_de_passe"])
        serveur.send_message(message)


def envoyer_alertes(articles):
    """Envoie un seul e-mail avec toutes les alertes pas encore envoyées.

    Si l'envoi échoue, rien n'est noté : les alertes repartiront
    au prochain lancement.
    """
    deja_envoyees = db.urls_deja_alertees()
    a_envoyer = [
        article for article in articles
        if est_une_alerte(article) and article["url"] not in deja_envoyees
    ]
    if not a_envoyer:
        print("Alertes : rien de nouveau à envoyer")
        return

    reglages = lire_reglages()
    if reglages is None:
        print(f"Alertes : {len(a_envoyer)} à envoyer, mais l'e-mail n'est pas réglé dans .env")
        return

    try:
        envoyer_email(
            f"Veille data contracts : {len(a_envoyer)} alerte(s)",
            ecrire_message(a_envoyer),
            reglages,
        )
    except smtplib.SMTPAuthenticationError:
        print("Alertes : adresse ou mot de passe refusé. Avec Gmail, il faut un mot de passe d'application")
        return
    except (smtplib.SMTPException, OSError) as erreur:
        print(f"Alertes : envoi impossible ({erreur})")
        return

    db.marquer_alertes(a_envoyer)
    print(f"Alertes : {len(a_envoyer)} envoyée(s) par e-mail")


if __name__ == "__main__":
    reglages = lire_reglages()
    if reglages is None:
        print("Il manque EMAIL_EXPEDITEUR, EMAIL_MOT_DE_PASSE ou EMAIL_DESTINATAIRES dans .env")
    else:
        envoyer_email("Test de la veille data contracts", "L'envoi d'e-mails fonctionne.", reglages)
        print("E-mail de test envoyé à", ", ".join(reglages["destinataires"]))