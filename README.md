# ClickUp pour Home Assistant

Affiche tes listes ClickUp comme des listes de tâches Home Assistant.

- Une liste ClickUp = une entité `todo.clickup_…`
- Choisis un espace entier : ses nouvelles listes apparaissent toutes seules en 5 minutes environ
- Cocher, décocher, ajouter, renommer, changer la date ou la description : tout part dans ClickUp
- Mise à jour depuis ClickUp toutes les minutes environ
- Les sous-tâches s'affichent sous la forme `Tâche › Sous-tâche`. Écrire `Tâche › Nouvelle étape` ajoute une sous-tâche
- Une tâche cochée dans Home Assistant reste visible 24 h, pour pouvoir annuler
- Supprimer n'est pas possible depuis Home Assistant, exprès : « Supprimer les éléments terminés » les effacerait aussi dans ClickUp

## Installation

1. HACS > menu ⋮ > Dépôts personnalisés : coller l'adresse de ce dépôt, type « Intégration ».
2. Télécharger « ClickUp », puis redémarrer Home Assistant.
3. Dans ClickUp : avatar > Settings > Apps > API Token > Generate.
4. Dans Home Assistant : Paramètres > Appareils et services > Ajouter > ClickUp, coller la clé, choisir les espaces ou les listes.

La clé reste dans Home Assistant. Ne la mets jamais dans ce dépôt.

## Tests

    pip install pytest-homeassistant-custom-component
    pytest
