# Gleamvault — brief « Roue des exemplaires en pile qui boucle, ordre choisi par l'utilisateur »

Tranché par l'utilisateur le 8 déc. 2026 sur maquette interactive (page Design https://claude.ai/artifact/MKL54moGfPJvwrECedjHhQ, style « Pile (boucle) »).
Suite de `fiche-roue-gradees.md` (roue v-172 / v-173) et de la vignette unique par carte (8 déc., `decisions.md`).

## Fiche : la pile
- Les exemplaires d'une carte (même carte, même langue) forment un **paquet** : la carte du dessus en grand, les suivantes derrière,
  un peu décalées (≈ 16 px à droite, 14 px en bas, −7 % de taille et plus sombres à chaque rang) ; 3 ou 4 cartes visibles au plus.
- **Glisser vers la gauche** : la carte du dessus suit le doigt, part sur le côté en tournant, puis revient se glisser **sous le paquet** (boucle sans fin).
  **Glisser vers la droite** : la carte du fond ressort et revient sur le dessus. Élan du doigt pris en compte (un geste rapide suffit).
- Gradés dans leur boîtier coloré (inchangé) ; lueur floue derrière la pile, de la couleur de la société (dorée pour un non gradé).
- Flèches ‹ ›, clavier, compteur « 2 / 4 » qui boucle (4 / 4 → 1 / 4), points, mise en avant dans « Mes exemplaires » : conservés.
  Toucher une ligne de la liste fait tourner le paquet par le chemin le plus court.
- Un seul exemplaire : fiche inchangée. « Animations réduites » : changement sans animation.
- Glissé maison (pointeur) à la place du défilement natif accroché de v-172 ; geste horizontal seulement (la fiche défile toujours verticalement).

## Ordre des exemplaires
- **Maintien ≈ 0,4 s** sur une ligne de « Mes exemplaires » : la ligne se soulève (×1,03, ombre, bordure jaune, vibration courte si possible),
  puis glisser pour la ranger ; les autres lignes s'écartent. Bouger de plus de 8 px avant la fin du maintien = défilement normal, rien ne bouge.
  Pas de poignée ⋮⋮ (refusée : trop lourd). Phrase d'aide : « Maintiens un exemplaire pour le déplacer ». Menu d'appui long du navigateur bloqué.
  Clavier : Alt + ↑ ↓ sur la ligne (aria-keyshortcuts, phrase d'aide reliée par aria-describedby).
- Le paquet suit l'ordre ; la carte affichée reste la même pendant le rangement.
- L'ordre est **enregistré dans les exemplaires et synchronisé** (nouveau champ à valider comme les autres, ex. `cleanGc`) ; sauvegarde ancienne
  sans ordre → ordre d'ajout. Pas de changement de format de synchro critique (pas de `MIN_VERSION`).
- **Vignette de la Collection = 1er exemplaire de cet ordre** (dessus du paquet), au lieu du 1er selon le tri ; le tri place toujours la carte.
- Vraie app : la liste défile dans la fiche → `touch-action` normal et `preventDefault` du `touchmove` seulement une fois la ligne soulevée.

## Tests
`tests/boitier_t.py` (roue) réécrit avant le code : paquet, boucle dans les deux sens, élan, flèches, clavier, compteur qui boucle, liste,
maintien / glisser / glisser sans maintien / clavier Alt, ordre gardé après rechargement, sauvegarde et synchro (champ piégé), vignette = dessus du paquet,
animations réduites, 320 / 412 / 1366 × thèmes × langues × Mode Safe, processeur ×6.

## RETEX
_Retours à noter ici._
- 8 déc. 2026 (v-176) : tests écrits avant le code (en échec sur v-175). Pile = cartes dans la même case d'une grille (`grid-area:1/1`), placées par `transform` à chaque image.
  - Bug trouvé en codant : les `z-index` des cartes passaient au-dessus des flèches ‹ › (impossibles à toucher) → `isolation:isolate` sur la pile ; faux bug du `--selftest`.
  - Une carte normale derrière un boîtier (plus haut) ne dépasse qu'à droite : le test vérifie « dépasse à droite, centre plus bas », pas le bas.
  - Un vrai glissé ne déclenche jamais le toucher de l'image (doigt capturé) : pas de garde en plus (elle n'était pas testable).
  - Pièges de test : faire défiler la ligne à l'écran avant d'appuyer (souris hors écran = rien) ; glisser assez loin pour franchir le milieu de la ligne voisine (espace entre lignes).
  - Non testable ici : maintien au doigt et vibration sur un vrai téléphone (la souris de test simule le geste) ; à valider sur le téléphone de l'utilisateur.
- v-177 : sur le téléphone de l'utilisateur, carte très petite (mode compact : hauteur calculée sur l'écran, ≈ 39 % de la largeur) et flèches sur les côtés, loin de la maquette → carte ≈ 60 % de la largeur (250 px au plus), rangée ‹ points · note et compteur › sous le paquet ; test à 412 × 780 (hauteur réelle d'un téléphone : à 915 px de haut le défaut ne se voyait pas).
