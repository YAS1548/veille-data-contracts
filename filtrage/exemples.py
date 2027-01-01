"""20 articles d'exemple (fictifs) au format commun, pour tester sans la collecte."""

# (titre, source, type, contenu, pertinent, axe attendu)
_DONNEES = [
    ("Getting started with data contracts", "rss", "article", "A data contract describes the schema between producers and consumers.", True, "schemas"),
    ("ODCS 3.2.0: what is new", "rss", "article", "The open data contract standard adds new fields.", True, "schemas"),
    ("JSON Schema tips for API teams", "devto", "article", "How to declare types and constraints.", True, "schemas"),
    ("Protobuf field numbering explained", "devto", "article", "Rules for evolving messages safely.", True, "schemas"),
    ("A study of contract languages", "arxiv", "publication", "We compare JSON Schema and Protobuf for data pipelines.", False, None),
    ("Detecting breaking changes in CI", "hackernews", "article", "Block a merge when schema compatibility fails.", True, "cicd"),
    ("Fuzzing REST APIs with Schemathesis", "rss", "article", "Schemathesis generates tests from an OpenAPI schema.", True, "cicd"),
    ("Schema validation in your pipeline", "devto", "article", "Add a validation step before deployment.", True, "cicd"),
    ("Schema evolution without outages", "rss", "article", "Keep backward compatibility between services.", True, "cicd"),
    ("Data mesh in practice", "rss", "article", "Domain ownership and data products at scale.", True, "data_mesh"),
    ("Building your first data product", "devto", "article", "A data product needs an owner and a data contract.", True, "data_mesh"),
    ("Federated data governance", "arxiv", "publication", "Governance by domain in a data mesh.", True, "data_mesh"),
    ("Schema drift broke our dashboards", "hackernews", "article", "Lessons on data reliability.", True, "alertes"),
    ("Gable announces a new tool", "rss", "article", "Gable checks producer code for data contract violations.", True, "alertes"),
    ("Entropy Data: the new name of Data Mesh Manager", "rss", "article", "Entropy Data manages data contracts.", True, "alertes"),
    ("How to repair a gable roof", "rss", "article", "Replace the tiles near the attic.", False, None),
    ("Clark Gable, a Hollywood legend", "rss", "article", "A look back at his films.", False, None),
    ("A new tool for photo editing", "hackernews", "article", "Crop and resize images quickly.", False, None),
    ("My favorite pasta recipes", "devto", "article", "Cooking at home on weekends.", False, None),
    ("New JavaScript framework released", "hackernews", "article", "Faster rendering for web apps.", False, None),
]

ARTICLES = [
    {
        "titre": titre,
        "url": f"https://example.com/article-{i}",
        "source": source,
        "type": type_,
        "date_publication": "2026-12-28",
        "contenu": contenu,
    }
    for i, (titre, source, type_, contenu, _, _) in enumerate(_DONNEES, 1)
]

ATTENDUS = [(pertinent, axe) for *_, pertinent, axe in _DONNEES]
