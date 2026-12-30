"""Collecte RSS, scraping et doublons (membre 3). Fonction publique : collecter_rss().

Test :  py -m collecte.rss   (depuis la racine du projet)
Prérequis : pip install feedparser requests beautifulsoup4
"""
import logging
import re
import time
from datetime import date
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import feedparser
import requests
from bs4 import BeautifulSoup


# Flux candidats : lancez ce fichier et remplacez ceux qui affichent 0 article.
FLUX = [
    "https://www.dataengineeringweekly.com/feed",
    "https://medium.com/feed/netflix-techblog",
    "https://medium.com/feed/gocardless-tech",
    "https://cloudblog.withgoogle.com/rss/",
    "https://martinfowler.com/feed.atom",
    "https://www.confluent.io/rss.xml",
    "https://www.getdbt.com/blog/rss.xml",
    "https://www.databricks.com/feed",
    "https://aws.amazon.com/blogs/big-data/feed/",
    "https://www.infoq.com/feed/",
    "https://engineering.fb.com/feed/",
    "https://www.entropy-data.com/news/rss.xml",
]

ENTETES = {"User-Agent": "veille-data-contracts/1.0 (projet universitaire)"}


def _texte_brut(html):
    return BeautifulSoup(html or "", "html.parser").get_text(" ", strip=True)


def _date(entree):
    d = entree.get("published_parsed") or entree.get("updated_parsed")
    return date(d.tm_year, d.tm_mon, d.tm_mday).isoformat() if d else date.today().isoformat()


def convertir(entree):
    """Convertit une entrée feedparser au format commun. None si inutilisable."""
    titre = _texte_brut(entree.get("title"))
    url = entree.get("link", "").strip()
    if not titre or not url:
        return None
    contenu = entree.get("content")
    html = contenu[0].get("value") if contenu else entree.get("summary")
    return {
        "titre": titre,
        "url": url,
        "source": "rss",
        "type": "article",
        "date_publication": _date(entree),
        "contenu": _texte_brut(html),
    }


def lire_flux(adresse):
    """Lit un flux. Une panne renvoie une liste vide, sans bloquer les autres."""
    try:
        reponse = requests.get(adresse, headers=ENTETES, timeout=15)
        reponse.raise_for_status()
        entrees = feedparser.parse(reponse.content).entries
        return [a for a in map(convertir, entrees) if a]
    except Exception as erreur:
        logging.warning("Flux ignoré %s : %s", adresse, erreur)
        return []


# --- Scraping des blogs sans flux ---

BLOGS = ["https://www.gable.ai/blog"]
AGENT = ENTETES["User-Agent"]
MAX_PAR_BLOG = 15


def telecharger(url):
    r = requests.get(url, headers={"User-Agent": AGENT}, timeout=15)
    r.raise_for_status()
    return r.text


def autorisation(url):
    """Renvoie la fonction qui dit si robots.txt permet de lire une page."""
    racine = "{0.scheme}://{0.netloc}".format(urlsplit(url))
    regles = RobotFileParser()
    r = requests.get(racine + "/robots.txt", headers={"User-Agent": AGENT}, timeout=15)
    if r.status_code == 404:
        return lambda page: True
    r.raise_for_status()  # en cas de doute, on ne collecte pas
    regles.parse(r.text.splitlines())
    return lambda page: regles.can_fetch(AGENT, page)


def liens_articles(html, page_blog):
    base = page_blog.rstrip("/") + "/"
    liens = []
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        url = urljoin(page_blog, a["href"]).split("#")[0].split("?")[0].rstrip("/")
        if url.startswith(base) and url not in liens:
            liens.append(url)
    return liens


def extraire(html, url):
    """Transforme la page d'un article au format commun. None si pas de titre."""
    page = BeautifulSoup(html, "html.parser")

    def meta(nom):
        balise = page.find("meta", property=nom)
        return balise.get("content", "").strip() if balise else ""

    h1 = page.find("h1")
    titre = meta("og:title") or (h1.get_text(" ", strip=True) if h1 else "")
    if not titre:
        return None
    balise_date = page.find("time", datetime=True)
    jour = meta("article:published_time") or (balise_date["datetime"] if balise_date else "")
    try:
        jour = date.fromisoformat(jour[:10]).isoformat()
    except ValueError:
        jour = date.today().isoformat()  # date absente : jour de la collecte
    for inutile in page(["script", "style", "nav", "header", "footer"]):
        inutile.decompose()
    corps = page.find("article") or page.find("main") or page
    return {"titre": titre, "url": url, "source": "scraping", "type": "article",
            "date_publication": jour, "contenu": corps.get_text(" ", strip=True)}


def collecter_blogs(blogs=BLOGS):
    articles = []
    for blog in blogs:
        try:
            permis = autorisation(blog)
            if not permis(blog):
                logging.warning("robots.txt interdit %s", blog)
                continue
            liens = liens_articles(telecharger(blog), blog)
        except Exception as erreur:
            logging.warning("Blog ignoré %s : %s", blog, erreur)
            continue
        for url in [u for u in liens if permis(u)][:MAX_PAR_BLOG]:
            try:
                article = extraire(telecharger(url), url)
                if article:
                    articles.append(article)
            except Exception as erreur:
                logging.warning("Page ignorée %s : %s", url, erreur)
            time.sleep(1)  # ne pas surcharger le site
    return articles


# --- Doublons ---

def normaliser_url(url):
    """https, sans www, sans / final, sans paramètres de suivi ni ancre."""
    p = urlsplit(url.strip())
    hote = p.netloc.lower().removeprefix("www.")
    params = [(k, v) for k, v in parse_qsl(p.query)
              if not k.startswith("utm_") and k not in ("source", "ref", "fbclid")]
    return urlunsplit(("https", hote, p.path.rstrip("/"), urlencode(params), ""))


def cle_titre(titre):
    return re.sub(r"\W+", " ", titre.lower()).strip()


def supprimer_doublons(articles):
    """Garde le premier article pour chaque URL et chaque titre long."""
    urls, titres, gardes = set(), set(), []
    for a in articles:
        url, titre = normaliser_url(a["url"]), cle_titre(a["titre"])
        # Un titre court (« Release notes ») peut désigner des articles différents.
        long = len(titre.split()) >= 5
        if url in urls or (long and titre in titres):
            continue
        urls.add(url)
        if long:
            titres.add(titre)
        gardes.append({**a, "url": url})
    return gardes


def collecter_rss(flux=FLUX, avec_scraping=True):
    """Articles des flux RSS et des blogs sans flux, sans doublons."""
    articles = []
    for adresse in flux:
        articles += lire_flux(adresse)
    if avec_scraping:
        articles += collecter_blogs()
    return supprimer_doublons(articles)


if __name__ == "__main__":
    for adresse in FLUX:
        print(f"{len(lire_flux(adresse)):4d} articles  {adresse}")
    print(f"{len(collecter_blogs()):4d} articles  blogs (scraping)")
    print(f"\nTotal sans doublons : {len(collecter_rss())}")