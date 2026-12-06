# Gleamvault — brief « Vérification avant gradation » (centrage recto/verso + bords et coins)

Préparé le 1er déc. 2026, choix validés par l'utilisateur le même jour. **Mis à jour le 6 déc. 2026** (mise en avant de la fonction + redressement par 4 coins, voir « Mise à jour du 6 déc. »). Base : v-156 (code dans `js/`, carte du code dans `CLAUDE.md`).
But : aider l'utilisateur à repérer les cartes qui valent le coup d'être envoyées en gradation, en mesurant le centrage **du recto et du verso** et en contrôlant les bords et les coins à partir de photos. **Gratuit, tout se passe dans le téléphone, aucune photo gardée ni envoyée.**

## Mise à jour du 6 déc. (retours de l'utilisateur)
Constat sur la version actuelle :
1. **La gradation est cachée** : un petit menu déroulant qu'on trouve en faisant défiler sous une carte possédée, alors que c'est une fonction qui apporte beaucoup à l'app pour un collectionneur.
2. **Le placement des contours n'est pas intuitif**, et **la mesure est faussée si la photo n'est pas prise bien droite**.
3. Le scan simple propose déjà un bon outil d'ajustement des 4 coins (détection auto, coins déplaçables avec loupe, boutons « Haut gauche / Haut droit / Bas droit / Bas gauche », −/+, « Recentrer », « Valider », message « Carte non trouvée sur la photo : place ses 4 coins. »). **On le reprend pour la gradation.**

Décisions :
- **Mise en avant** (voir « Points d'entrée »).
- **Parcours en deux temps par face** : (1) les 4 coins de la carte avec l'outil du scan → redressement ; (2) 4 lignes du cadre intérieur sur la carte redressée. On abandonne les 8 lignes par face sur la photo brute.
- **Alerte d'angle trop fort** et ratios affichés en direct.
- Note : le test du 6 déc. sur un fond sombre sans carte (photo noire + « Carte non trouvée ») était volontaire, pas un bug d'affichage.

## Décisions de l'utilisateur (1er déc.)
1. Pastille « Candidate » au seuil **PSA 10 / CGC Gem Mint 10**. En plus, **afficher les mesures relevées face aux cibles plus strictes** (CGC Pristine 10, BGS Pristine 10 / Gold Label, BGS Black Label) pour ceux qui les visent.
2. **Aucune photo gardée** : seulement les mesures.
3. **Les trois jeux** (Pokémon, Magic, One Piece). Bien gérer les cartes sans bordure (surtout One Piece : illustrations alternatives, manga ; aussi Magic sans bordure).
4. **Le centrage du verso compte autant que celui du recto** : il fait partie du parcours normal et de la pastille.

## Ce que l'outil promet (et ne promet pas)
- **Centrage recto et verso** : mesuré, avec des chiffres (ex. « Recto 53/47 gauche-droite, 58/42 haut-bas · Verso 62/38, 55/45 »). Fiable sur une bonne photo, mais c'est une mesure approximative (± 1 point) : le dire.
- Le redressement corrige la **perspective** (photo pas tout à fait droite), **pas** le flou, une carte bombée ni la déformation de l'objectif. Un angle très fort fait perdre du détail du côté éloigné : alerte (voir étape 4).
- **Bords et coins** : *aide au contrôle*, pas une note. Vues zoomées + détection du blanchiment sur le verso + liste à cocher.
- **Surface** (rayures, lignes d'impression) : hors de portée d'une photo de téléphone, seulement dans la liste à cocher.
- Le résultat s'affiche comme « **note maximale permise par le centrage** » (la plus basse des deux faces décide), jamais comme une note prévue : « Le centrage permet au mieux PSA 10 · CGC Gem Mint 10 · BGS 9.5. Les coins, les bords et la surface décident du reste. »

## Barème de centrage (à vérifier sur les pages officielles au moment du codage)
Rangé dans une constante (`GRADE_CENTER`) avec la date de relevé et les liens, pour être mis à jour facilement. Format : pire côté / meilleur côté. **Chaque note exige le recto ET le verso** ; la note permise est la meilleure dont les deux faces passent.

| Société | Note | Recto | Verso |
|---|---|---|---|
| PSA | 10 Gem Mint | ≈ 55/45 (texte officiel : « 55/45 à 60/40 ») | 75/25 |
| PSA | 9 Mint | ≈ 60/40 à 65/35 | 90/10 |
| PSA | 8 NM-MT | ≈ 65/35 à 70/30 | 90/10 |
| CGC | Pristine 10 | 50/50 | 50/50 (à confirmer) |
| CGC | Gem Mint 10 | 55/45 | 75/25 |
| BGS (sous-note centrage) | 10 | 50/50 dans un sens, 55/45 dans l'autre | à relever (≈ 55/45 à 60/40) |
| BGS (sous-note centrage) | 9.5 | 55/45 | à relever (≈ 60/40) |
| BGS (sous-note centrage) | 9 | 60/40 | à relever |

Sources : psacard.com/resources/cardgradingstandards, cgccards.com/card-grading/grading-scale, beckett.com/grading/scale. Pour PSA, appliquer la valeur stricte (55/45) pour « compatible 10 » et signaler la zone 55/45–60/40 comme « limite ». Les cases « à relever » sont lues sur la page officielle avant de coder ; ne jamais inventer une valeur.

**Bloc « Cibles exigeantes »** (replié, sous le résultat) : CGC Pristine 10, BGS Pristine 10 / Gold Label (Gold = Pristine 10 et Gem Mint 9.5), BGS Black Label (les 4 sous-notes à 10, donc centrage 10). Pour chacune, **recto et verso** : la mesure relevée face à la cible, « atteint » / « manque N points », avec la mention « mesure approximative, à ± 1 point ».

## Points d'entrée (mise en avant, 6 déc.)
- **Fiche d'une carte possédée** : bouton bien visible « Vérifier pour la gradation » dans le haut de la fiche, **sorti des options repliées**. Si la carte a déjà été vérifiée : résumé en une ligne (pastille + note permise + date) et bouton « Refaire la vérification ».
- **Juste après l'ajout d'une carte par scan** : proposition discrète « Vérifier son centrage ? » (Oui / Plus tard). Pas de répétition si l'utilisateur répond « Plus tard » plusieurs fois de suite (réglage « Ne plus proposer » dans les Réglages).
- **Collection** : filtre « Gradation » (candidates / à vérifier / pas vérifiées) mis en avant dans la barre de filtres, pastilles lisibles sur les vignettes.
- Pas de bouton pour les cartes déjà enregistrées comme gradées.

## Parcours
1. **Point d'entrée** : voir ci-dessus.
2. **Photo du recto, puis photo du verso** (deux étapes du même parcours ; le verso peut être passé, mais l'app le redemande à l'enregistrement et la carte reste alors « À vérifier »). Appareil photo ou galerie. Consignes courtes en pictogrammes (même style que l'aide du scan) : carte à plat sur fond uni sombre, pas de reflet, téléphone le plus parallèle possible, sortie de la sleeve.
3. **Contrôle de chaque photo** avant mesure : flou (variance du laplacien), reflets (zones saturées), carte trop petite ou coupée → « Reprendre une photo » avec la raison.
4. **Temps 1 — les 4 coins de la carte (outil du scan, réutilisé tel quel)** : détection auto des 4 coins (même détection des bords que le scan) ; si rien n'est trouvé, quadrilatère par défaut et message « Carte non trouvée sur la photo : place ses 4 coins. » Coins déplaçables au doigt avec la loupe, boutons de sélection de coin, −/+ pour un pas fin, « Recentrer », « Valider ». **Le code est partagé avec le scan** (un seul composant, pas de copie), en gardant le comportement actuel du scan.
   - **Redressement** à la validation : correction de perspective (homographie) vers un rectangle aux proportions de la carte (63 × 88 mm), à une résolution suffisante pour la mesure (ex. ≥ 1000 px de haut si la photo le permet).
   - **Alerte d'angle** : si le quadrilatère est trop loin d'un rectangle (angles des coins hors d'environ 90° ± 12°, ou rapport des côtés opposés au-delà d'environ 1,15 : seuils à régler sur les tests), message « Photo prise trop de biais : la mesure sera moins précise. Reprendre la photo plus droite ? » (Reprendre / Continuer quand même). Si on continue, la mesure est marquée « approximative+ » et la carte ne peut pas être « Candidate » sur cette face.
5. **Temps 2 — détection du cadre intérieur** sur la carte redressée, par profils de gradient : recto = limite bordure / illustration (ou cadre jaune Pokémon) ; verso = limite de la bordure unie (bleu Pokémon, brun Magic, verso One Piece). Proposition de **4 lignes** (gauche, droite, haut, bas) ; les bords extérieurs sont ceux de l'image redressée. Si aucune limite nette n'est trouvée au recto : carte probablement sans bordure (voir Cas particuliers) ; le verso reste mesurable.
6. **Ajustement des 4 lignes**, avec la même logique que l'outil des coins pour que ce soit familier : lignes déplaçables au doigt avec la loupe, boutons « Gauche / Droite / Haut / Bas » pour choisir la ligne, −/+ pour avancer d'un pixel, « Réinitialiser » (revient à la détection auto), « Retour aux coins » (refaire le temps 1). **Ratios affichés en direct** pendant le déplacement (ex. « G/D 54/46 · H/B 51/49 »), avec la couleur de la zone (vert compatible PSA 10, orange limite, rouge au-delà).
7. **Résultat** : ratios gauche/droite et haut/bas **du recto et du verso**, barre visuelle par face, note maximale par société (la face la plus faible décide, et on dit laquelle : « limité par le verso »), zone « limite » en orange, bloc « Cibles exigeantes ».
8. **Bords et coins** : 4 vues zoomées des coins + 4 des bords, recto et verso, prises sur les photos redressées. Sur le verso : détection du **blanchiment** = pixels nettement plus clairs que la couleur de bordure dans une bande de quelques pixels le long du bord ; résultat par coin / bord : « RAS » ou « Blanchiment probable, à regarder de près » avec la zone entourée. Recto : seulement les vues zoomées.
9. **Liste à cocher** (enregistrée) : coins nets · bords sans éclat ni blanchiment · surface sans rayure ni trace · pas de pli.
10. **Enregistrer** : les mesures sont gardées sur la carte, avec leur date. Les photos sont oubliées à la fermeture.

## Pastille dans la collection
- **« Candidate »** : centrage compatible PSA 10 / CGC Gem Mint 10 **au recto et au verso** (verso mesuré obligatoire), aucune face mesurée « de biais », aucune alerte de blanchiment, liste à cocher entièrement validée.
- **« À vérifier »** : verso pas mesuré, une face mesurée de biais, un point en limite ou en alerte, ou liste incomplète.
- Rien si la carte n'a pas été vérifiée.
- Pastille lisible sur la vignette ; filtre « Gradation » mis en avant dans la Collection. Pas de montant : visible en Mode Safe.

## Cas particuliers
- **Cartes sans bordure au recto** (One Piece illustrations alternatives / manga, Magic sans bordure, certaines full art) : le centrage du recto ne se mesure pas → message clair (« Cette carte n'a pas de bordure au recto : son centrage n'est pas noté de la même façon »). **Le verso reste mesuré** (il a toujours une bordure). La pastille se base alors sur le verso, les bords, les coins et la liste. Placement manuel des lignes du recto possible si l'utilisateur le veut.
- Les full art Pokémon gardent une bordure jaune ou argentée : centrage du recto mesurable.
- **Cartes gradées** déjà enregistrées comme telles : pas de bouton.
- **Cartes manuelles** : autorisé.

## Données
- Nouveau champ sur l'entrée de collection : `gc` = `{d, f:{lr,tb,sk?}|null, b:{lr,tb,sk?}|null, edges:{…}|null, chk:{…}, nb:bool, st:'cand'|'check'}` (`f` = recto, `b` = verso ; nombres arrondis au dixième ; `sk` = face mesurée de biais ; `nb` = recto sans bordure). Synchronisé avec le reste (quelques dizaines d'octets).
- Réglage local « Ne plus proposer la vérification après un scan ».
- **Aucune photo gardée ni envoyée.**
- `cleanEntry` valide le nouveau champ (bornes, types, clés connues, `sk` booléen) : à ajouter au test d'intrusion.

## Technique
- Nouveau fichier `js/gradation.js` (chargé après `scan.js`), ajouté au service worker, à `tools/bump.mjs`, à `decoupage_t` / test « même version partout » et à la carte du code.
- **Outil des 4 coins sorti de `scan.js` en composant partagé** (utilisé par le scan et la gradation) ; vérifier que le scan se comporte exactement comme avant (test de non-régression).
- Homographie et rééchantillonnage en canvas, aucune bibliothèque externe, CSP inchangée, aucun `on…=`.
- FR + EN pour chaque texte (`i18n.js`, une clé par ligne), accords via `t()`.
- Accessibilité : coins et lignes déplaçables aussi au clavier (flèches) sur PC, boutons nommés, zones de toucher ≥ 24 px.

## Tests
- **Images synthétiques** de cartes à centrage connu (50/50, 55/45, 60/40, 70/30), **recto et verso des 3 jeux**, tournées, **en perspective (angles faibles, moyens, forts)**, avec bruit et léger flou : après redressement, mesure à ± 1 point près jusqu'à l'angle limite ; détecteurs vérifiés en sabotant le calcul (homographie désactivée → l'écart doit apparaître).
- Angle trop fort → alerte, choix Reprendre / Continuer, face marquée de biais, pas de « Candidate ».
- Photo sans carte (fond uni) → « Carte non trouvée sur la photo : place ses 4 coins. », quadrilatère par défaut, pas de plantage.
- Ratios en direct = ratios du résultat final ; −/+ déplace d'un pixel ; « Réinitialiser » et « Retour aux coins » fonctionnent.
- Note permise limitée par le verso (recto 50/50, verso 80/20 → pas PSA 10, message « limité par le verso »), et l'inverse.
- Blanchiment artificiel sur un coin du verso (3 couleurs de verso) → détecté au bon endroit ; verso propre → « RAS ».
- Photo floue, reflet, carte coupée → refus avec la bonne raison.
- Carte sans bordure au recto → message, pas de chiffre faux, verso mesuré, pastille basée sur verso / bords / coins / liste.
- Verso passé → « À vérifier » et rappel à l'enregistrement.
- Points d'entrée : bouton visible sur la fiche, résumé si déjà vérifiée, proposition après scan (et « Ne plus proposer »), filtre Gradation.
- Scan : non-régression de l'outil des 4 coins.
- Pastilles et filtre : candidate / à vérifier / rien ; bloc « Cibles exigeantes » recto et verso (atteint / manque N points) ; synchro et restauration d'une sauvegarde avec `gc` (y compris piégé).
- Écrans : 320 / 412 / 1366, sombre / clair, FR / EN, Mode Safe ; données extrêmes (chaque texte conditionnel affiché au moins une fois).

## Niveau de vérification
Grosse évolution : **Version à publier** (contrôle complet) puis **Contrôle béton si l'utilisateur le demande**. Captures (320 / 412 / 1366, sombre / clair) et accord avant de pousser sur `main`.

## Ce qui ne change pas
Noms internes (`pf_*`, base `pokefolio`, table `user_data`), CSP stricte, Mode Safe, accord explicite avant tout push sur `main`.

## RETEX
- 6 déc. 2026 (Claude Code) : l'outil des 4 coins était déjà commun au scan et à la gradation depuis le 2 déc. (`cgCornerEditor` dans `js/cardgeom.js`) ; il est réutilisé tel quel, sans changer une ligne, donc le scan se comporte exactement comme avant.
- Le redressement par homographie tient ± 1 point jusqu'à une perspective forte (haut 28 % plus étroit) sur les images fabriquées ; sans homographie (interpolation simple des coins), l'écart atteint 2 points dès un angle faible : c'est le sabotage du selftest.
- Seuils de biais retenus : 90° ± 12° et 1,15 ; sur les images fabriquées, la perspective se voit surtout dans le rapport des côtés (1,04 faible, 1,12 moyen, 1,39 fort), les angles restant sous 6°.
- Photo sans carte : la détection ne trouve aucune tache → rectangle par défaut et « Carte non trouvée sur la photo : place ses 4 coins. » ; une carte coupée par le bord reste refusée (« Carte coupée »).
- Règle utile au Contrôle béton : une rangée de pastilles qui défile de côté est signalée comme « sort de la fenêtre » ; préférer le retour à la ligne.
