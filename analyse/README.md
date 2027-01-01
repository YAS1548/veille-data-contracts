# Analyse

`analyser(articles)` reçoit les articles filtrés et renvoie une nouvelle liste
qui conserve leurs champs et ajoute `resume` (jusqu'à trois phrases
sélectionnées par fréquence avec NLTK) et `breaking_change`. Le découpage
utilise les tokenizers NLTK sans corpus à télécharger ; un texte vide donne un
résumé vide.

`calculer_tendances(articles)` renvoie un dictionnaire par axe (`schemas`,
`cicd`, `data_mesh`, `alertes`), contenant les décomptes par semaine ISO
(`AAAA-Www`). Les dates absentes/invalides et axes inconnus sont ignorés.

`comparatif_outils(articles)` renvoie les six technologies surveillées. Les
champs techniques sont volontairement `à vérifier` et chaque entrée donne un
lien officiel. La version est extraite de la release GitHub la plus récente
collectée pour le dépôt ; si aucune version exploitable n'est trouvée, elle
reste `à vérifier`.

## Branchement

`main.py` charge déjà automatiquement `analyser()` avant d'enregistrer les
articles. Les tendances et le comparatif sont fournis comme fonctions, mais
leur affichage dans les pages nécessite que le membre responsable du web les
appelle depuis `web/app.py` et adapte les gabarits ; ces fichiers ne sont pas
modifiés ici.

Lancer les tests de cette partie depuis la racine du projet :

```powershell
python -m pytest tests/test_analyse.py
```
