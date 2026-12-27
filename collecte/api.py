import os
import requests
import xml.etree.ElementTree as ET
import re
from html import unescape
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

GITHUB_REPOS = [
    "bitol-io/open-data-contract-standard",
    "datacontract/datacontract-cli",
    "schemathesis/schemathesis",
    "json-schema-org/json-schema-spec",
    "protocolbuffers/protobuf",
    "bufbuild/buf"
]

def nettoyer_html(texte):

    texte = re.sub(r"<[^>]+>", " ", texte)

    return unescape(texte).strip()

def collecter_github():

    articles = []

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    for repo in GITHUB_REPOS:

        url = f"https://api.github.com/repos/{repo}/releases"

        try:
            response = requests.get(
                url,
                headers=headers,
                params={"per_page": 10},
                timeout=15
            )

            response.raise_for_status()

            releases = response.json()

            for release in releases:

                article = {
                    "titre": release.get("name") or release.get("tag_name", ""),
                    "url": release.get("html_url", ""),
                    "source": "github",
                    "type": "release",
                    "date_publication": (
                        release.get("published_at", "")[:10]
                    ),
                    "contenu": release.get("body") or ""
                }

                articles.append(article)

        except requests.RequestException as error:
            print(f"Erreur GitHub pour {repo}: {error}")

    return articles

def collecter_arxiv():

    articles = []

    url = "https://export.arxiv.org/api/query"

    params = {
        "search_query": (
            'all:"data contract" OR '
            'all:"data reliability" OR '
            'all:"data mesh"'
        ),
        "start": 0,
        "max_results": 20,
        "sortBy": "submittedDate",
        "sortOrder": "descending"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        root = ET.fromstring(response.content)

        namespace = {
            "atom": "http://www.w3.org/2005/Atom"
        }

        entries = root.findall("atom:entry", namespace)

        for entry in entries:

            titre = entry.findtext(
                "atom:title", "", namespace
            )

            contenu = entry.findtext(
                "atom:summary", "", namespace
            )

            lien = entry.find(
                "atom:id", namespace
            )

            date = entry.findtext(
                "atom:published", "", namespace
            )

            article = {
                "titre": " ".join(titre.split()),
                "url": lien.text if lien is not None else "",
                "source": "arxiv",
                "type": "publication",
                "date_publication": date[:10],
                "contenu": " ".join(contenu.split())
            }

            articles.append(article)

    except (requests.RequestException, ET.ParseError) as error:
        print(f"Erreur arXiv : {error}")

    return articles


def collecter_hackernews():

    articles = []

    base_url = "https://hacker-news.firebaseio.com/v0/"

    mots_cles = [
        "data contract",
        "data reliability",
        "data mesh",
        "data quality",
        "schema"
    ]

    try:

        response = requests.get(
            base_url + "newstories.json",
            timeout=15
        )

        response.raise_for_status()

        story_ids = response.json()[:30]

        for story_id in story_ids:

            try:

                item_response = requests.get(
                    f"{base_url}item/{story_id}.json",
                    timeout=15
                )

                item_response.raise_for_status()

                story = item_response.json()

                if not story or story.get("type") != "story":
                    continue

                titre = story.get("title", "")

                texte = story.get("text", "")

                contenu = titre + " " + texte

                if not any(
                    mot in contenu.lower()
                    for mot in mots_cles
                ):
                    continue

                date = datetime.fromtimestamp(
                    story.get("time", 0),
                    tz=timezone.utc
                ).strftime("%Y-%m-%d")

                article = {
                    "titre": titre,
                    "url": story.get(
                        "url",
                        f"https://news.ycombinator.com/item?id={story_id}"
                    ),
                    "source": "hackernews",
                    "type": "article",
                    "date_publication": date,
                    "contenu": nettoyer_html(texte)
                }

                articles.append(article)

            except requests.RequestException as error:
                print(
                    f"Erreur pour Hacker News {story_id}: {error}"
                )

    except requests.RequestException as error:
        print(f"Erreur Hacker News : {error}")

    return articles


def collecter_devto():

    articles = []

    url = "https://dev.to/api/articles/search"

    recherches = [
        "data contract",
        "data reliability",
        "data mesh"
    ]

    headers = {
        "User-Agent": "DataContractsMonitoring/1.0"
    }

    for recherche in recherches:

        params = {
            "q": recherche,
            "per_page": 20
        }

        try:

            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=15
            )

            response.raise_for_status()

            results = response.json()

            for item in results:

                article = {
                    "titre": item.get("title", ""),
                    "url": item.get("url", ""),
                    "source": "devto",
                    "type": "article",
                    "date_publication": (
                        item.get("published_at", "")[:10]
                    ),
                    "contenu": item.get("description") or ""
                }

                articles.append(article)

        except requests.RequestException as error:
            print(f"Erreur Dev.to ({recherche}) : {error}")

    return articles


def supprimer_doublons(articles):

    articles_uniques = {}

    for article in articles:

        url = article.get("url")

        if url and url not in articles_uniques:
            articles_uniques[url] = article

    return list(articles_uniques.values())


def collecter_api():

    articles = []

    collecteurs = [
        collecter_github,
        collecter_arxiv,
        collecter_hackernews,
        collecter_devto
    ]

    for collecteur in collecteurs:

        try:

            resultats = collecteur()

            articles.extend(resultats)

            print(
                f"{collecteur.__name__} : "
                f"{len(resultats)} articles récupérés"
            )

        except Exception as error:

            print(
                f"Erreur dans {collecteur.__name__}: {error}"
            )

    articles = supprimer_doublons(articles)

    print(f"Total : {len(articles)} articles uniques")

    return articles