# Gleamvault — brief « Cartes gradées : cadre façon boîtier »

Validé par l'utilisateur le 7 déc. 2026 (option A, sur maquette). Petit chantier, à faire **après** `ameliorations-7-dec.md`.

## But
Repérer d'un coup d'œil, dans la Collection, un exemplaire gradé (champ `grade.co` renseigné), sans rien masquer.

## Ce qui existe (v-164)
- Une vignette par exemplaire (`entryTile` dans `js/collection.js`). Un exemplaire gradé a déjà sa propre vignette.
- Le compteur `.badge` (en haut à gauche) additionne tous les exemplaires de la même carte dans la même langue (`copiesOf`). Le drapeau `.lbadge` est en haut à droite.
- La note s'affiche dans `.gbadge` (texte « PSA 10 », posé sur l'image en bas à gauche) dans la vignette et dans la liste des exemplaires de la fiche (`js/fiche.js`).
- Les sociétés sont listées dans `GRADERS` (`js/prix.js`) : PSA, CGC, BGS, CCC, PCA, Collect Aura.

## À faire
1. **Vignette d'un exemplaire gradé** (Collection seulement, pas la wishlist) : l'illustration est entourée d'un **cadre épais façon boîtier**. Au-dessus de l'illustration, **dans le cadre**, une **bande d'étiquette** qui ne recouvre jamais l'image contient :
   - le **drapeau de langue** à gauche ;
   - « **PSA 10** » (`gradeStr`) au centre ;
   - le **compteur** « ×N » à droite, seulement si N > 1.
   Dans ce cas, `.lbadge` et `.badge` ne s'affichent pas aussi dans les coins (pas de doublon). Nom, extension, numéro et prix sous l'image : inchangés. Le `.gbadge` posé sur l'image disparaît de ces vignettes.
2. **Une couleur par société**, la même partout (vignette, fiche, filtre éventuel). Fond clair et texte foncé de la même teinte, contraste AA en sombre comme en clair :
   PSA rouge · CGC bleu · BGS gris anthracite · CCC vert d'eau · PCA violet · Collect Aura ambre · société inconnue : neutre.
   Ce sont nos propres couleurs : **ne pas imiter les logos ni les étiquettes officielles** des sociétés.
3. **Fiche** : dans la liste des exemplaires, `.gbadge` prend la couleur de la société.
4. Une carte avec plusieurs exemplaires gradés (sociétés ou notes différentes) a une vignette-boîtier par exemplaire, chacune avec sa couleur. Les exemplaires non gradés gardent une vignette normale.
5. Mode Safe : la note n'est pas un montant et reste visible.

## Tests (dans `tests/`)
- Vignette gradée : bande présente, drapeau et compteur dans la bande, aucun élément de la bande ne chevauche l'image, pas de drapeau ni de compteur en double dans les coins.
- 6 sociétés + société inconnue : couleur attendue, contraste AA (`a11y_t.py`).
- Même carte : PSA 10, CGC 9,5 et un exemplaire non gradé → 2 boîtiers et 1 vignette normale, compteur ×3.
- Données extrêmes : nom très long, « Collect Aura 10 » à 320 px sans débordement ni texte coupé, ×999.
- 320 / 412 / 1366, sombre / clair, FR / EN, Mode Safe.

## Règles communes
CSP inchangée, aucun `on…=`. Textes FR / EN. Version à publier : contrôle complet, captures, puis **accord de l'utilisateur** avant `git push` sur `main`.

## RETEX
_Retours à noter ici._
- 7 déc. 2026 (v-169, branche `claude/serene-knuth-jhmao1`) : suite `tests/boitier_t.py` (5 parties, 12 sabotages), écrite avant le code et en échec sur v-168.
  - Ancien défaut trouvé : la règle `.gbadge{position:absolute}` des vignettes s'appliquait aussi à la fiche → « PSA 10 » sortait de la ligne de l'exemplaire et finissait caché sous la barre du bas. Règle limitée à `.tile .gbadge`.
  - Ancien défaut trouvé (données multi-jeux, absentes de `a11y_t`) : nombres du sélecteur de jeu à 75 % d'opacité, contraste 3,5:1. Opacité retirée.
  - Piège : le texte de remplacement d'une image absente (`.noimg`, gris) devient illisible sur le fond clair du boîtier → couleur de la société.
- 7 déc. 2026 (v-170) : vu sur des captures avec de vraies proportions de carte : dans le boîtier, l'image gardait sa hauteur naturelle (228 px dans 209) → bas de la carte coupé (numéro invisible). Les tests utilisaient des images carrées de 1 px, qui ne débordent jamais : `bande` affiche maintenant des images 63 × 88. Leçon : tester une mise en page d'image avec une image aux vraies proportions.
