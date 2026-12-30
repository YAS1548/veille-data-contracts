"""Tests de la collecte par API, avec de fausses réponses (sans Internet)."""
import pytest
import requests

from collecte import api

CHAMPS = ["titre", "url", "source", "type", "date_publication", "contenu"]

RELEASE = {
    "name": "v1.1.1", "tag_name": "v1.1.1", "body": "Notes de version",
    "html_url": "https://exemple.test/release",
    "published_at": "2026-12-20T10:00:00Z",
}
HN = {"hits": [
    {"title": "Why data contract matters", "url": "https://exemple.test/hn",
     "created_at": "2026-12-21T10:00:00Z", "objectID": "1", "story_text": None},
    {"title": "Ask HN: data contract tools?", "url": None,
     "created_at": "2026-12-22T10:00:00Z", "objectID": "2",
     "story_text": "<p>Which one?</p>"},
    {"title": "Hors sujet", "url": "https://exemple.test/autre",
     "created_at": "2026-12-22T10:00:00Z", "objectID": "3", "story_text": None},
]}
DEVTO = [{
    "title": "Guide data mesh", "url": "https://exemple.test/devto",
    "published_at": "2026-12-23T10:00:00Z", "description": "Un guide",
}]
ARXIV = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<id>https://exemple.test/arxiv</id><title>Data
 contracts</title><summary>Resume</summary>
<published>2026-12-24T10:00:00Z</published></entry></feed>"""


class FausseReponse:
    def __init__(self, donnees):
        self.donnees = donnees
        self.content = donnees

    def raise_for_status(self):
        pass

    def json(self):
        return self.donnees


@pytest.fixture
def appels(monkeypatch):
    """Remplace Internet par les fausses réponses et note les appels."""
    liste = []

    def faux_get(url, **options):
        liste.append((url, options))
        if "api.github.com" in url:
            return FausseReponse([RELEASE])
        if "arxiv" in url:
            return FausseReponse(ARXIV)
        if "algolia" in url:
            return FausseReponse(HN)
        return FausseReponse(DEVTO)

    monkeypatch.setattr(api.requests, "get", faux_get)
    return liste


def test_format_commun_sans_doublon(appels):
    articles = api.collecter_api()
    assert {a["source"] for a in articles} == {"github", "arxiv", "hackernews", "devto"}
    for article in articles:
        for champ in CHAMPS:
            assert champ in article, f"Champ manquant : {champ}"
        assert len(article["date_publication"]) == 10
    urls = [article["url"] for article in articles]
    assert len(urls) == len(set(urls))


def test_github_titre_avec_depot(appels):
    titres = [article["titre"] for article in api.collecter_github()]
    assert "datacontract/datacontract-cli v1.1.1" in titres


def test_github_avec_et_sans_token(appels, monkeypatch):
    monkeypatch.setattr(api, "GITHUB_TOKEN", None)
    api.collecter_github()
    assert "Authorization" not in appels[-1][1]["headers"]
    monkeypatch.setattr(api, "GITHUB_TOKEN", "faux-token")
    api.collecter_github()
    assert appels[-1][1]["headers"]["Authorization"] == "Bearer faux-token"


def test_hackernews(appels):
    articles = api.collecter_hackernews()
    assert len(articles) == 2  # l'article hors sujet est écarté
    assert articles[1]["url"] == "https://news.ycombinator.com/item?id=2"
    assert articles[1]["contenu"] == "Which one?"


def test_panne_reseau(monkeypatch):
    def panne(*valeurs, **options):
        raise requests.ConnectionError("réseau coupé")

    monkeypatch.setattr(api.requests, "get", panne)
    assert api.collecter_api() == []



import feedparser

from collecte import rss

XML_RSS = ('<rss version="2.0"><channel><item><title>T</title><link>http://a.com/1</link>'
           '<pubDate>Mon, 28 Dec 2026 10:00:00 GMT</pubDate>'
           '<description>&lt;b&gt;monde&lt;/b&gt;</description></item></channel></rss>')


def test_rss_format_commun():
    article = rss.convertir(feedparser.parse(XML_RSS).entries[0])
    for champ in CHAMPS:
        assert champ in article, f"Champ manquant : {champ}"
    assert article["date_publication"] == "2026-12-28"
    assert article["contenu"] == "monde"


def test_rss_flux_en_panne():
    assert rss.lire_flux("adresse-invalide") == []


def test_rss_doublons():
    articles = [{"titre": "T", "url": "http://www.a.com/x/?utm_source=z"},
                {"titre": "T", "url": "https://a.com/x"}]
    assert len(rss.supprimer_doublons(articles)) == 1


def test_rss_scraping():
    liste = '<a href="/blog/un">1</a><a href="/about">x</a>'
    assert rss.liens_articles(liste, "https://a.com/blog") == ["https://a.com/blog/un"]
    page = '<h1>Titre</h1><article>Texte</article>'
    assert rss.extraire(page, "https://a.com/blog/un")["contenu"] == "Texte"    