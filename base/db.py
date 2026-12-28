import sqlite3
from contextlib import closing
from pathlib import Path

# veille.db se trouve à la racine du projet
CHEMIN_BASE = Path(__file__).resolve().parent.parent / "veille.db"

# Le format commun de l'équipe
CHAMPS = [
    "titre", "url", "source", "type", "date_publication", "contenu",
    "score", "axe", "resume", "breaking_change",
]


def connecter():
    """Ouvre la base. row_factory permet d'écrire ligne["titre"]."""
    connexion = sqlite3.connect(CHEMIN_BASE)
    connexion.row_factory = sqlite3.Row
    return connexion


def creer_table():
    """Crée les tables si elles n'existent pas encore."""
    with closing(connecter()) as connexion, connexion:
        connexion.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                titre            TEXT NOT NULL,
                url              TEXT NOT NULL UNIQUE,
                source           TEXT NOT NULL,
                type             TEXT NOT NULL,
                date_publication TEXT,
                contenu          TEXT,
                score            INTEGER,
                axe              TEXT,
                resume           TEXT,
                breaking_change  INTEGER DEFAULT 0
            )
        """)
        # Mémoire des alertes, pour ne jamais envoyer deux fois la même
        connexion.execute("""
            CREATE TABLE IF NOT EXISTS alertes_envoyees (
                url        TEXT PRIMARY KEY,
                date_envoi TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def enregistrer(articles):
    """Ajoute les articles et renvoie seulement ceux qui sont nouveaux.

    Un article dont l'url est déjà dans la base est ignoré.
    """
    creer_table()
    colonnes = ", ".join(CHAMPS)
    # Les ? protègent la base contre les injections SQL
    marques = ", ".join("?" for _ in CHAMPS)
    requete = f"""
        INSERT INTO articles ({colonnes}) VALUES ({marques})
        ON CONFLICT(url) DO NOTHING
    """
    nouveaux = []
    with closing(connecter()) as connexion, connexion:
        for article in articles:
            valeurs = [article.get(champ) for champ in CHAMPS]
            valeurs[-1] = int(bool(valeurs[-1]))  # True/False devient 1/0
            resultat = connexion.execute(requete, valeurs)
            if resultat.rowcount == 1:  # 1 = ajouté, 0 = déjà présent
                nouveaux.append(article)
    return nouveaux


def lister(axe=None, source=None, date=None, texte=None):
    """Renvoie les articles, du plus récent au plus ancien.

    Tous les filtres sont facultatifs.
    date  : garde les articles publiés à partir de ce jour (AAAA-MM-JJ)
    texte : cherche dans le titre et le contenu
    """
    creer_table()
    requete = "SELECT * FROM articles WHERE 1 = 1"
    valeurs = []
    if axe:
        requete += " AND axe = ?"
        valeurs.append(axe)
    if source:
        requete += " AND source = ?"
        valeurs.append(source)
    if date:
        requete += " AND date_publication >= ?"
        valeurs.append(date)
    if texte:
        requete += " AND (titre LIKE ? OR contenu LIKE ?)"
        valeurs += [f"%{texte}%", f"%{texte}%"]
    requete += " ORDER BY date_publication DESC, id DESC"

    with closing(connecter()) as connexion:
        articles = [dict(ligne) for ligne in connexion.execute(requete, valeurs)]
    for article in articles:
        article["breaking_change"] = bool(article["breaking_change"])
    return articles


def urls_deja_alertees():
    """Renvoie les url des articles déjà envoyés par e-mail."""
    creer_table()
    with closing(connecter()) as connexion:
        lignes = connexion.execute("SELECT url FROM alertes_envoyees")
        return {ligne["url"] for ligne in lignes}


def marquer_alertes(articles):
    """Note que ces articles ont été envoyés par e-mail."""
    creer_table()
    with closing(connecter()) as connexion, connexion:
        connexion.executemany(
            "INSERT OR IGNORE INTO alertes_envoyees (url) VALUES (?)",
            [(article["url"],) for article in articles],
        )


if __name__ == "__main__":
    creer_table()
    print("Base prête :", CHEMIN_BASE)
    print("Nombre d'articles :", len(lister()))