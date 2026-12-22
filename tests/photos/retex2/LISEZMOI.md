# Photos du RETEX 2 (18 déc. 2026)

Photos d'annonces eBay testées par l'utilisateur. Brief : `docs/briefs/retex-2.md` (résultat attendu pour chacune).

- `*-capture.jpg` : capture d'écran de la galerie du téléphone (barre d'état et bandes noires comprises), c'est ce que l'utilisateur a importé.
- `*.webp` : image d'origine téléchargée depuis eBay (format servi par eBay).

Manque encore (à ajouter par l'utilisateur) : le verso du Dracaufeu en WebP (`dracaufeu-obf-verso.webp`). Le recto du Noctali en scan est arrivé le 20 déc. (`noctali-recto-scan-capture.jpg`).

## Verdicts du labo

- `labo-2026-12-20.json` : export brut du labo de gradation fait par l'utilisateur le 20 déc. 2026 (8 photos, mode photos du vendeur, moteur v-190), noms de la galerie du téléphone.
- `references.json` : le même, rangé par fichier de ce dossier (résultat attendu du banc permanent) : mesure automatique v-190, verdicts, référence corrigée à la main (coins ramenés à la taille du fichier, lignes, G/D et H/B) et `coinsMain` (coins vraiment déplacés). Correspondance : `1000003237` = `pharamp-cri-recto-capture.jpg`, `1000003196` = `dracaufeu-mew-recto-toploader-capture.jpg`, `1000003183` = `dracolosse-asc-recto-presentoir.webp`, `1000003179` = `dracaufeu-obf-recto-toploader.webp`, `1000003167` = `pikachu-asc-recto-capture.jpg`, `1000003165` = `dracolosse-asc-recto-fond-sombre-capture.jpg`, `1000003163` = `dracolosse-asc-recto-fond-blanc-capture.jpg` (contour jugé faux mais coins non déplacés : seules les lignes sont corrigées), `1000003158` = `noctali-recto-scan-capture.jpg` (pas encore jugé).
- `labo-2026-12-21.json` : export du labo du 21 déc. 2026 (cas 7, moteur v-194) : `1000003356` = `dracolosse-asc-recto-plein-cadre.jpg` (image d'origine, 1220 × 1638), `1000003347` = `dracolosse-asc-recto-plein-cadre-capture.jpg` (capture réduite à l'envoi, coins remis à l'échelle) ; les deux rangés dans `references.json` (`auto_v194`).
- Les captures ont été réduites à l'envoi (1159 × 2576 au lieu de 1220 × 2712) : coins de référence remis à l'échelle ; G/D et H/B inchangés.

## Références de centrage (`centrage.json`, 22 déc. 2026, lot 10d)
Vrai bord et cadre imprimé des 36 photos, lus à l'œil par Claude à l'aveugle (agrandissements sans tracé, règle décalée au hasard, moteurs consultés après), à ± 0,1 mm environ. Bas illisible sur trois étuis (02, 03, 06). À valider par l'utilisateur. Pour le centrage, elles remplacent les lignes de `references.json` ; les coins de `references.json` et `etuis/references.json` servent toujours à l'ancien banc (`retex2_t.py`).

## `etuis/` (20 déc. 2026, banc des étuis, lot A-2)
20 photos de l'utilisateur, cartes en toploader (avec un cadre noir derrière la carte), fond jaune, lumière faible. Nom = numéro + carte.
Correspondance avec les fichiers envoyés : 01 = 1000003315, 02 = 3314, 03 = 3313, 04 = 3311, 05 = 3310, 06 = 3312, 07 = 3307, 08 = 3309,
09 = 3308, 10 = 3306, 11 = 3305, 12 = 3304, 13 = 3300, 14 = 3302, 15 = 3303, 16 = 3297, 17 = 3298, 18 = 3295, 19 = 3296, 20 = 3299.
`references.json` : 13 contours placés par Claude et validés par l'utilisateur ; les 7 autres (02, 03, 06, 07, 14, 16, 20, que Claude avait faux de 2 à 7 %) placés par l'utilisateur dans le labo (`labo-2026-12-20-etuis.json`).
Recalées par Claude le 20 déc. (session A-2), validées par l'utilisateur le même jour : 11 (coin bas droit posé sur l'illustration) et 12 (droite et bas sur l'illustration ; bas invisible, déduit des proportions).
État de l'app au départ (mode photos du vendeur) : 11 refusées (« étui » ou « coupée »), 9 mesurées avec un contour faux (3,9 à 13,8 % de la hauteur de la carte).
