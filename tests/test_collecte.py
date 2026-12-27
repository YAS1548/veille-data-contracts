from collecte.api import collecter_api

articles = collecter_api()

print("\nQuelques articles récupérés :")

for article in articles[:5]:

    print("--------------------")

    print("Titre :", article["titre"])
    print("Source :", article["source"])
    print("Type :", article["type"])
    print("Date :", article["date_publication"])
    print("URL :", article["url"])

champs_obligatoires = [
    "titre",
    "url",
    "source",
    "type",
    "date_publication",
    "contenu"
]

for article in articles:

    for champ in champs_obligatoires:
        assert champ in article, f"Champ manquant : {champ}"

print("Tous les articles respectent le format commun.")

urls = [article["url"] for article in articles]

assert len(urls) == len(set(urls))

print("Aucun doublon.")