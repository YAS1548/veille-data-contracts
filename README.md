# Outil de veille sur les Data Contracts

Projet de veille technologique, sujet 6. L'outil collecte l'actualité des data contracts, garde ce qui est utile, le résume et envoie des alertes.

## 1. Installation (une seule fois)

Aucune base de données à installer : SQLite est inclus dans Python.

Les commandes sont pour Windows (PowerShell). Tapez-les une par une.

**Récupérer le projet** :

```powershell
git clone  https://github.com/YAS1548/veille-data-contracts.git  
cd veille-data-contracts
```

**Créer l'environnement et l'activer :**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

`(venv)` doit apparaître au début de la ligne. Sous Mac ou Linux, on active avec `source venv/bin/activate`.

**Installer les bibliothèques :**

```powershell
pip install -r requirements.txt
```

**Vérifier que tout marche :**

```powershell
python -m base.db
python -m pytest
```

Vous devez voir `Base prête`, puis des tests en `passed`.

**Créer votre branche** (remplacez `2` par votre numéro de membre) :

```powershell
git switch -c membre2
```

## 2. À chaque fois que vous travaillez

**Avant de coder :** ouvrez un terminal dans le dossier du projet, activez l'environnement et récupérez le travail des autres.

```powershell
.\venv\Scripts\Activate.ps1
git switch main
git pull
git switch membre2
git merge main
```

**Après avoir codé :** testez, puis envoyez votre travail.

```powershell
python -m pytest
git add .
git commit -m "Ce que j'ai fait"
git push -u origin membre2
```

Quand votre partie fonctionne, ouvrez une *pull request* sur GitHub vers `main` et prévenez le membre 1.

## 3. Qui travaille où

| Membre | Fichier | Fonction à écrire |
|---|---|---|
| 1 | `base/db.py` | `enregistrer(articles)` et `lister(axe, source, date, texte)` |
| 1 | `diffusion/alertes.py` | `envoyer_alertes(articles)` |
| 1 | `main.py` | Lance toute la chaîne |
| 2 | `collecte/api.py` | `collecter_api()` |
| 3 | `collecte/rss.py` | `collecter_rss()` |
| 3 | `planificateur.py` | Lance `main.py` chaque jour |
| 4 | `filtrage/filtre.py` | `filtrer(articles)` |
| 5 | `analyse/analyse.py` | `analyser(articles)` |
| 6 | `web/app.py` | Pages Flask |

Ne changez pas le nom d'une fonction sans prévenir le membre 1.

## 4. Format commun d'un article

Toutes les parties s'échangent des listes d'articles dans ce format :

```python
{
    # Remplis par les membres 2 et 3
    "titre": "...",
    "url": "...",                      # unique, évite les doublons
    "source": "github",                # github, arxiv, rss...
    "type": "release",                 # release, article ou publication
    "date_publication": "2026-12-26",  # AAAA-MM-JJ
    "contenu": "...",                  # texte brut, sans HTML

    # Ajoutés par le membre 4
    "score": 4,
    "axe": "cicd",                     # schemas, cicd, data_mesh ou alertes

    # Ajoutés par le membre 5
    "resume": "...",
    "breaking_change": True,           # True ou False
}
```

## 5. Règles

- Ne codez jamais directement sur `main`.
- Ne mettez jamais un mot de passe ou un token dans le code. Créez un fichier `.env` à la racine du projet : Git l'ignore, il reste sur votre PC.

  ```
  GITHUB_TOKEN=votre_token
  ```

- Si vous ajoutez une bibliothèque, écrivez son nom dans `requirements.txt` et prévenez l'équipe. Les autres relancent `pip install -r requirements.txt`.

## 6. Lancer l'outil

Copiez d'abord `.env.example` sous le nom `.env` et remplissez-le :

```powershell
copy .env.example .env
```

Puis lancez toute la chaîne :

```powershell
python main.py
```

Pour repartir d'une base vide, supprimez le fichier `veille.db`.