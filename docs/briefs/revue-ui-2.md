# Gleamvault — brief « Revue d'interface : améliorations et finitions » (lot 17)

Demandé par l'utilisateur le 24 déc. 2026, même revue que `revue-ui-1.md` (lot 16), à faire **après** lui.
Deux sessions : 17a (points 1 à 4), puis 17b (points 5 à 7).

## 17a. Améliorations
1. **En-tête sur tablette** : à 768, 800 et 834 px, l'en-tête passe sur deux lignes (112 px au lieu de 59) et les icônes se collent au logo.
   Cause : `@media (max-width:860px)` (`.hwrap{flex-wrap:wrap}`, `nav{order:3;flex-basis:100%}`), alors que la barre du bas ne prend le relais qu'à 720 px.
   À faire : une seule ligne de 721 à 860 px si le menu tient, FR et EN ; sinon deux lignes avec les icônes à droite.
2. **Filtre Gradation** (`.cf-gc`) : à 390 px il prend deux lignes, et la première carte commence à 374 px du haut.
   À faire : une seule ligne qui défile de côté sur téléphone. Il reste **toujours visible** (choix du 6 déc.). Même règle pour Tout / Cartes / Scellé ; une pastille active hors de l'écran est ramenée dans la vue.
3. **Numéro coupé sur les vignettes** (`.tile .meta`) : « Étincelles Déferlantes · 027/1… ». Le nom de l'extension se raccourcit, le numéro et la version (reverse, holo) restent entiers. Collection et Wishlist.
4. **Boutons trop petits au doigt**, zone touchable mesurée à 390 px : étoile de la Wishlist 29 × 28, réglage des bonnes affaires 24 × 24, « Rentabilité » 24 de haut, corbeille de la fiche 32 × 32 et tout près de « Modifier ».
   À faire : viser 44 × 44 de zone touchable (agrandir la zone, pas forcément le dessin), sans qu'une zone en recouvre une autre. Si 44 est impossible, prendre le maximum et le noter dans le RETEX.

## 17b. Finitions
5. **Emojis à côté des icônes dessinées** : 🔍 💶 📷 🖼️ 🔒 ⬇ dans la gradation et le scan, 🏷 dans la Wishlist, 🗑 dans l'éditeur. Les remplacer par des dessins de `icons.js`, même trait que les icônes existantes, `aria-hidden`.
   Pas touchés : les messages courts (🔔 dans un toast) et les textes de partage.
6. **Drapeaux écrasés à 320 px** dans le choix de langue d'Ajouter (`.langseg .lflag`) : English et 日本語 réduits à un trait. `flex:none` sur le drapeau ; vérifier que les trois langues tiennent toujours.
7. **Wishlist vide** : ajouter un bouton « ＋ Ajouter une carte » (texte `go_add`, déjà traduit), comme dans la Collection vide.

## Tests permanents
- Un test par point, chacun avec son sabotage. Point 1 : hauteur de l'en-tête à 721, 768, 834 et 860 px.
- FR et EN, sombre et clair, 320 / 412 / 768 / 1366, Mode Safe, noms très longs.

## Critère de fin
Captures avant / après montrées à l'utilisateur à chaque session, un test par point, contrôle complet à 0 point, puis accord de l'utilisateur avant `git push` sur `main`.

## Pas couvert par la revue
Scan et caméra, résultat d'une gradation, produits scellés, connexion, interface en anglais, vrai téléphone, lecteur d'écran.

## RETEX
_Retours à noter ici._
