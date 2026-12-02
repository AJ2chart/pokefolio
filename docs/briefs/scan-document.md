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
