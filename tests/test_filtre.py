from filtrage.exemples import ARTICLES, ATTENDUS
from filtrage.filtre import filtrer


def article(titre, contenu="", type_="article", url="https://example.com/x"):
    return {"titre": titre, "contenu": contenu, "type": type_, "url": url}


def test_article_pertinent_garde():
    r = filtrer([article("Data contracts in production")])
    assert r[0]["score"] == 3 and r[0]["axe"] == "schemas"


def test_hors_sujet_rejete():
    assert filtrer([article("My favorite pasta recipes")]) == []


def test_un_mot_dans_le_texte_ne_suffit_pas():
    assert filtrer([article("Weekly news", "one line about protobuf")]) == []


def test_pluriel_et_tiret():
    assert filtrer([article("Handling breaking-changes")])[0]["axe"] == "cicd"


def test_gable_toit_rejete():
    assert filtrer([article("Repairing a gable roof")]) == []


def test_new_tool_seul_rejete():
    assert filtrer([article("A new tool for photos")]) == []


def test_release_depot_surveille():
    a = article("v1.2.0", type_="release",
                url="https://github.com/bufbuild/buf/releases/tag/v1.2.0")
    assert filtrer([a])[0]["axe"] == "cicd"


def test_liste_originale_non_modifiee():
    a = article("Data mesh")
    filtrer([a])
    assert "score" not in a


def test_exemples():
    gardes = {a["url"] for a in filtrer(ARTICLES)}
    for a, (pertinent, _) in zip(ARTICLES, ATTENDUS):
        assert (a["url"] in gardes) == pertinent, a["titre"]


def test_blog_officiel_garde():
    a = article("Our roadmap", url="https://entropy-data.com/news/roadmap")
    assert filtrer([a])[0]["axe"] == "alertes"


def test_nom_du_blog_ignore():
    a = article("Gable Blog | AI Data Curation", "Published by Gable.",
                url="https://gable.ai/blog/ai-data-curation")
    assert filtrer([a]) == []


def test_chaine_avec_la_base(tmp_path, monkeypatch):
    from base import db

    monkeypatch.setattr(db, "CHEMIN_BASE", tmp_path / "test.db")
    articles = [{**a} for a in ARTICLES]
    assert len(db.enregistrer(filtrer(articles))) == len(db.lister()) > 0
    assert db.lister(axe="cicd")