# Gleamvault — brief « Scan en mode document »

Décidé le 2 déc. 2026 : refaire la prise de vue du scan à la manière du mode « document » des applis photo. La carte est détourée et redressée **avant** la reconnaissance. Version 1 à développer, puis à affiner au fil des retours d'expérience (section RETEX en bas).

## Pourquoi
- Aujourd'hui : photo prise librement, puis détection des bords après coup et 4 cadrages essayés au hasard. L'empreinte d'image (pHash) tolère mal une carte tournée, en perspective ou mal découpée, et l'OCR se perd dans le décor.
- Objectif : fournir une image de la carte seule, droite, aux proportions exactes (63 × 88 mm), à la reconnaissance par l'image **et** à la lecture du texte.

## Parcours
1. **Ouverture du scan** : aperçu caméra en direct (`getUserMedia`, caméra arrière, résolution la plus haute disponible). L'import depuis la galerie reste possible et passe par le même redressement.
2. **Détection en direct** : le contour de la carte (quadrilatère) est dessiné par-dessus l'aperçu, analysé sur une image réduite plusieurs fois par seconde.
   - Contour gris : rien de fiable. Contour vert : carte détectée, proportions proches de 63/88 (tolérance à régler selon la perspective).
   - Consigne courte en haut, qui change selon la situation : « Approche la carte », « Carte coupée », « Reflet détecté, incline un peu », « Ne bouge plus… ».
3. **Déclenchement automatique** quand le contour reste stable environ 0,5 s (coins qui bougent de moins de quelques pixels) et que l'image est nette. Le bouton de déclenchement manuel reste disponible. Option dans les Réglages pour couper le déclenchement automatique.
4. **Contrôle de la prise** : flou (variance du laplacien) et reflets (zones saturées) mesurés sur la carte redressée. Si ça ne va pas : « Reprendre » avec la raison, comme dans l'outil de gradation.
5. **Redressement** : correction de perspective (homographie) vers un rectangle 63 × 88, sur l'image en pleine résolution (pas sur l'aperçu réduit).
6. **Ajustement manuel (repli)** : si aucun contour n'est trouvé, ou à la demande (« Ajuster les coins »), 4 poignées déplaçables au doigt avec loupe, en pré-plaçant un rectangle centré. Même composant que l'outil de gradation si possible.
7. **Reconnaissance** sur l'image redressée :
   - **Image** : pHash de la carte entière et de l'illustration, sans les 4 cadrages au hasard (on peut garder 1 ou 2 légers décalages pour absorber l'imprécision des coins). Seuils actuels (≤ 26 et 8 points d'avance) à revoir sur les vraies photos : ils devraient pouvoir être resserrés.
   - **Texte** : OCR limité aux zones connues de chaque jeu (nom en haut ; numéro et code d'extension en bas), au lieu de toute l'image. Zones définies par jeu (Pokémon, One Piece, Magic) en proportions de la carte.
   - Règles de décision inchangées (numéro lu + image qui tranche, grille « cartes qui ressemblent à ta photo » si pas sûr).
8. **Carte à l'envers** : si la reconnaissance échoue, réessayer automatiquement l'image tournée de 180°.

## Étape 2 (après les premiers retours)
- **Reconnaissance en continu** : calculer le pHash sur les images stables de l'aperçu, et ouvrir la carte dès qu'elle est nettement reconnue, sans même déclencher la photo.
- **Scan à la chaîne** : après une carte ajoutée, retour direct à l'aperçu pour la suivante, avec un compteur « 3 cartes ajoutées ».

## Cas particuliers
- **Fond clair ou à motifs** : la détection peut échouer. Consigne « Pose la carte sur un fond uni sombre » et repli vers l'ajustement manuel.
- **Sleeves et toploaders** : risque de détecter le bord du toploader au lieu de la carte. Si le rectangle trouvé est trop grand par rapport aux proportions, chercher un second contour à l'intérieur.
- **Cartes holo / full art / reflets** : alerte reflet plutôt qu'une reconnaissance ratée sans explication.
- **Cartes gradées en boîtier** : hors périmètre v1 (étiquette, boîtier épais) ; le contour du boîtier ne doit pas être pris pour une carte (proportions différentes).
- **Appareil sans caméra (PC) ou permission refusée** : import depuis la galerie, comme aujourd'hui, avec redressement et ajustement des coins.

## Technique
- Canvas seulement, **pas d'OpenCV.js** (≈ 8 Mo) : détection des bords maison (niveaux de gris, flou, gradient, recherche des 4 lignes dominantes ou du plus grand quadrilatère convexe). Réutiliser et mettre en commun la détection des coins et l'homographie de `js/gradation.js` (module partagé, par ex. `js/cardgeom.js`, chargé avant `scan.js` et `gradation.js`).
- Analyse de l'aperçu sur une image réduite (≈ 320 px de large) pour tenir au moins 8 à 10 analyses par seconde sur un téléphone moyen ; `requestAnimationFrame` avec saut d'images si le téléphone est lent. Arrêt de la caméra dès qu'on quitte le scan ou que l'app passe en arrière-plan (`visibilitychange`).
- Nouveau fichier ajouté au service worker, à `tools/bump.mjs`, aux tests « même version partout » / découpage et à la carte du code.
- CSP inchangée, aucun `on…=`, aucune bibliothèque externe, **aucune photo gardée ni envoyée**.
- FR + EN pour chaque texte (`i18n.js`), accessibilité : poignées utilisables au clavier sur PC, boutons nommés, zones de toucher ≥ 24 px.

## Tests
- **Images synthétiques** de cartes des 3 jeux posées sur différents fonds (sombre uni, bois, clair, motifs), tournées, en perspective, avec bruit, flou et reflet simulé : coins trouvés à quelques pixels près, taux de reconnaissance comparé **avant / après** (même jeu d'images que le test de reconnaissance actuel).
- Carte dans un toploader simulé : c'est bien la carte qui est retenue.
- Déclenchement automatique : ne se déclenche pas sur un contour qui bouge, se déclenche sur un contour stable.
- Performance avec processeur ralenti ×6 : l'aperçu reste fluide.
- Détecteurs vérifiés en sabotant le calcul, comme pour les autres suites.

## À valider par l'utilisateur
- Essais sur de vraies cartes, à la lumière d'une pièce : cartes normales, holo, full art, en sleeve, en toploader ; fond de table habituel.
- Ressenti du déclenchement automatique (trop rapide, trop lent ?).

## RETEX
_Retours d'expérience à noter ici au fil des essais (date, ce qui a marché ou pas, réglage modifié)._
- 2 déc. 2026 — v1 développée. Mesure sur un même jeu de 240 photos fabriquées (`tests/reco_mesure.py` : 8 cartes × 10 situations × 3 jeux, faux serveurs, vrai Tesseract) : version en ligne 48/240 (20,0 %) ; ancien scan avec le chemin de `tools/phash.mjs` réparé 103/240 (42,9 %) ; nouveau scan 236/240 (98,3 %), 0 erreur. Photos fabriquées : à confirmer avec de vraies cartes.
- Bug trouvé en route : depuis le découpage du 1er déc., `import('./tools/phash.mjs')` dans `js/scan.js` visait `js/tools/` (inexistant) → reconnaissance par l'image muette en v-156/157. Chemin pris depuis la page (`PHASH_URL`), test permanent (`scan_document_t --only image`).
- Détection : Sobel + droites (Hough orienté), paires de droites parallèles → quadrilatères notés (appui des côtés, côtés qui ne se prolongent pas au-delà des coins, proportions 0,65–0,84, surface²). Étui transparent : bande de « plastique » juste à l'intérieur d'au moins 3 côtés → plus grand contour intérieur (marge de 6 %) aux bords nets sous lesquels on ne voit pas le plastique (sinon un boîtier gradé faisait prendre le bas de son étiquette pour le haut de la carte). Proportions minimales passées de 0,62 à 0,65 (un mélange bords du boîtier + bas de la carte faisait 0,62). Carte coupée : 2 bords parallèles qui sortent de l'image + 1 bord qui les relie → conseil « recule ».
- Limite connue : carte à bord noir (One Piece) sur fond sombre : son bord est invisible ; le cadre intérieur est pris (à ~4 % du bord, la reconnaissance passe quand même) ou les coins sont demandés à la main. Conseil écrit « Pose la carte sur un fond uni, d'une autre couleur que son bord » au lieu de « fond uni sombre » (un fond sombre est justement le mauvais cas pour ces cartes) — à valider par l'utilisateur.
- Seuils : photo refusée si reflet > 2 % de pixels brûlés ou netteté < 0,035 (sur le jeu : les 23 photos « reflet » signalées sur 24, aucune autre). Déclenchement : contour stable à 1,5 % près pendant 500 ms, image nette et sans reflet. Analyse ≈ 320 px, au plus 10 fois par seconde (intervalle = max(100 ms, 2,5 × durée de l'analyse)).
- Pièges corrigés pendant les tests : bouton photo câblé deux fois par la vue Ajouter (la caméra s'ouvrait deux fois) ; fenêtre des coins plus haute que l'écran sur téléphone (titre et ✕ inatteignables).
- Contrôle béton (2-3 déc.) : toutes les suites, passe processeur ×6 et autotests au vert. Piège trouvé dans l'outillage : `--only <partie>` en autotest ne lançait aucun sabotage et affichait quand même « every sabotage was caught » (faux vert) ; corrigé dans `tests/commun.py` (partie acceptée, autotest vide = échec).
- 3 déc. 2026 — Retour de l'utilisateur : carte brillante (bordure argent, pochette à bord noir) dans un étui rigide sur du bois clair : « pas de contour, rien », coins à la main de travers ; en gradation « Carte coupée ou introuvable ». Cause (photo réelle analysée hors dépôt) : le contour retenu mêlait le haut de la carte aux côtés de l'étui ; la règle de l'étui attendait un rebord plus clair que le fond, il est ici plus sombre. Nouvelle règle, seulement sur fond coloré : côté d'étui = on voit juste à l'intérieur la teinte du fond, à peine plus sombre ou aussi clair (une bordure de la teinte du fond est bien plus claire ou plus sombre) ; chaque côté du contour est soit un côté d'étui, soit sur la droite d'un contour intérieur sans côté d'étui → c'est la carte. Garde-fous prouvés par les tests : fond gris/noir exclu (sinon le noir d'une bordure Magic passait pour le fond), « côté commun » (sinon le cadre intérieur de cartes sans étui était pris). Gradation : relais par la détection du scan quand la carte est « introuvable » (bois, motifs) ; carte dans un étui → « sors-la de son étui » au lieu d'un centrage faux. Photo de test : `toploader='epais'` sur `boisclair` (`tests/cartes_synth.py`), jamais la photo de l'utilisateur.
- Limites connues (affichées à chaque passage des tests, `INFO`) : une veine du bois parallèle au haut de l'étui, juste au coin de la carte (10/12 trouvés) ; un étui qui remplit presque la photo n'est pas reconnu en gradation (centrage faux, comme avant). Cartes à bordure jaune dans un étui sur bois clair : trouvées 12/12 (ancien code 4/12), dans le test permanent.
