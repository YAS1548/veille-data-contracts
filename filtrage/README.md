# Filtrage et classification (membre 4)

## Méthode
- Texte normalisé (minuscules, tirets remplacés), recherche de mots entiers, pluriel accepté.
- 3 points par mot-clé présent dans le titre, 1 point s'il est présent dans le texte.
- Article gardé à partir de 3 points ; axe = celui qui a le plus de points.
- « gable » est ignoré si le texte parle de toiture ou de Clark Gable.
- « new tool » ne compte que si un autre mot-clé est présent.
- Les releases des 6 dépôts surveillés reçoivent 3 points.
- Les blogs officiels (Gable, Entropy Data) reçoivent 3 points sur l'axe alertes.
- Évaluation : échantillon moitié gardés, moitié rejetés, pondéré par la taille de chaque groupe.

## Précision et rappel (à compléter après la mesure)
- Nombre d'articles classés à la main :
- Précision : 
- Rappel : 
- Seuil retenu et pourquoi :
- Exemples d'erreurs :

## Commandes
    python -m pytest tests/test_filtre.py
    python -m filtrage.evaluation exporter
    python -m filtrage.evaluation mesurer

## Limites
Des mots-clés ne comprennent pas le sens : un article peut être gardé à tort ou oublié.
