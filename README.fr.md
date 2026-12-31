<img src="custom_components/clickup/brand/icon.png" alt="" width="96">

# ClickUp pour Home Assistant

[English version](README.md)

Tes listes ClickUp deviennent des listes de tâches Home Assistant, sur tes tableaux de bord, dans tes automatisations et avec ton assistant vocal.

> Projet communautaire non officiel. Il n'est ni fait, ni approuvé, ni suivi par ClickUp ou Home Assistant.

## Fonctions

- Une entité `todo` par liste ClickUp
- Cocher, décocher, ajouter, renommer, changer la date ou la description : tout part dans ClickUp
- Les changements faits dans ClickUp arrivent en une minute environ
- Choisis un espace entier : ses nouvelles listes apparaissent toutes seules en 5 minutes environ
- Les sous-tâches s'affichent `Tâche › Sous-tâche`. Ajouter `Tâche › Nouvelle étape` crée une sous-tâche
- Une tâche cochée dans Home Assistant reste visible 24 h, pour pouvoir annuler
- Fonctionne avec la version gratuite de ClickUp
- En français et en anglais

## Installation

Il faut Home Assistant 2026.3 ou plus récent.

1. Dans Home Assistant, ouvre HACS (ou le Marketplace), puis ⋮ > Dépôts personnalisés.
2. Colle `https://github.com/SIM0N-F/ha-clickup` et choisis le type **Intégration**.
3. Télécharge **ClickUp**, puis redémarre Home Assistant.

## Réglage

1. Dans ClickUp : avatar > **Settings** > **Apps** > **API Token** > **Generate**, puis copie la clé (elle commence par `pk_`).
2. Dans Home Assistant : **Paramètres** > **Appareils et services** > **Ajouter une intégration** > **ClickUp**.
3. Colle la clé, puis choisis des espaces entiers, des listes seules, ou les deux.

Le bouton **Configurer** de l'intégration permet de changer ce choix plus tard.

La clé donne accès à tout ton compte ClickUp. Elle est enregistrée seulement dans ton Home Assistant et envoyée seulement à ClickUp. Ne la publie jamais dans une « issue ».

## Bon à savoir

- **On ne peut pas supprimer une tâche depuis Home Assistant, exprès.** « Supprimer les éléments terminés » l'effacerait aussi dans ClickUp.
- Cocher une tâche lui donne le statut fermé de sa liste. La décocher lui rend le premier statut ouvert.
- Les tâches déjà fermées dans ClickUp ne sont pas affichées.
- ClickUp accepte 100 requêtes par minute sur la plupart des formules. Au-delà de 40 listes, les mises à jour sont espacées.

## Licence

[MIT](LICENSE). ClickUp est une marque de son propriétaire.
