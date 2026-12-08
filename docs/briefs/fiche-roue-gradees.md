# Gleamvault — brief « Cartes gradées : étoile dans la Collection, roue des exemplaires dans la fiche »

Tranché par l'utilisateur le 7 déc. 2026 (questions en session), à la suite de `boitier-gradees.md` : le boîtier dans la grille
(v-170 : carte trop petite ; v-171 « juste milieu » 5 px : vignette plus haute qui décale la grille, non publiée, commit `6385652`) est déplacé dans la fiche.

## Collection
- ~~Une vignette par exemplaire~~ → **une seule vignette par carte** depuis le 8 déc. (voir RETEX et `decisions.md`), **toutes alignées** (même hauteur, carte en taille normale) : plus de boîtier dans la grille.
- Un exemplaire gradé porte une **petite étoile dorée en bas à gauche de l'image**, avec dedans le nombre d'exemplaires gradés
  de cette carte (même carte, même langue) **s'il y en a plus d'un**. Drapeau et compteur restent dans les coins du haut.
- Wishlist inchangée.

## Fiche (au toucher d'une vignette)
- La grande image devient une **roue des exemplaires** de la carte (même carte, même langue), qu'on fait tourner en glissant
  à gauche / à droite, **placée sur l'exemplaire touché**.
- Un exemplaire gradé y apparaît **dans son boîtier** : cadre et bande de la couleur de sa société (drapeau, « PSA 10 »), carte entière.
- Un exemplaire non gradé : image normale. Un seul exemplaire non gradé (ou carte non possédée) : fiche inchangée.
- Ordinateur et clavier : flèches ‹ › et touches du clavier (accessibilité), compteur « 2 / 3 ».
- L'exemplaire affiché est mis en avant dans la liste « Mes exemplaires ».

## Tests
`tests/boitier_t.py` réécrit : vignette alignée + étoile (nombre seulement si > 1), roue (exemplaire touché, glisser, flèches, clavier,
compteur), boîtier entier aux couleurs de la société, données extrêmes, 320 / 412 / 1366 × thèmes × langues × Mode Safe + audit de `a11y_t`.

## RETEX
_Retours à noter ici._
- 8 déc. 2026 (v-172) : `boitier_t` réécrit avant le code (en échec sur v-171). Roue = défilement natif accroché (`scroll-snap`), sans bibliothèque ni geste à la main.
  - Vu sur capture : un filet de l'exemplaire voisin dépassait au bord (largeur arrondie au pixel) → espace de 16 px entre exemplaires, position calculée sur le pas réel ; test « un seul exemplaire visible ».
  - Piège de test : les images des exemplaires hors écran se chargent à l'approche (chargement différé) ; n'attendre que les images visibles.
  - Demande de l'utilisateur : étoile dans la même colonne que le compteur → position calculée depuis `--pill`, test d'alignement à 2 px.
- v-173 : sur le téléphone de l'utilisateur, carte collée à gauche dans le boîtier (la règle `.sh.compact .sh-img{width:auto}` l'emportait) ; le test mesure maintenant la carte réellement dessinée (centrée, bords ≈ 5 px) avec une image aux proportions TCGdex, pas une image pile 63/88 qui masquait le défaut.
- 8 déc. 2026 (après v-173) : sur la capture de l'utilisateur, 2 Mew (un gradé, un non) donnaient 2 vignettes identiques « 2 » → une seule vignette par carte (voir `decisions.md`), regroupée après filtres et tri ; test `meme` réécrit (en échec avant la correction) + 3 bugs du `--selftest`.
