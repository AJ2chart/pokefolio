# Gleamvault — brief « Nouveau moteur de gradation dans l'app » (lot 14)

Écrit le 22 déc. 2026, après l'essai de la v-197 par l'utilisateur : Psykokwak 226/217 (Héros Transcendants), bordure argentée, toploader, lumière orange. Bordure non reconnue, lignes gauche, droite et bas restées à 6 mm du bord, contour un peu faux en bas à droite.

## Objectif

Depuis la fiche d'une carte : photo → centrage mesuré, sans placer de coins ni de lignes dans le cas normal. Le moteur existe déjà dans le labo (lots 10a et 10b) ; ce lot le branche, il ne le réinvente pas.

Résultats du banc (10d, 36 photos) : centrage chiffré 68 fois sur 69 (ancien moteur : 10), écart médian 0,8 point, 65 mesures sur 68 à 3 points ou moins, pire écart 3,7.

## Ce qui existe

- `labo/trouver.js` : charge OpenCV à la demande (`lfLoad`), prépare l'image officielle (`lfRef`, `lfRefFrom`, secours Scrydex `lfScrydex`), trouve la carte (`lfFind`).
- `labo/bord.js` : vrai bord et centrage (`lfEdges`), sans OpenCV.
- `labo/dos-pokemon.webp` : image du dos Pokémon.
- `labo/reconnaitre.js` : **hors du lot**. Depuis une fiche, la carte est déjà connue.
- La règle de sécurité de la page (CSP) autorise déjà jsDelivr et WebAssembly : a priori rien à y changer.

## Quand garder l'ancien moteur

Sans message d'erreur, avec le parcours actuel (coins puis lignes) :
- OpenCV pas chargé (hors ligne, réseau coupé, vieux téléphone) ;
- pas d'image officielle, ou image illisible par le navigateur (One Piece) ;
- verso sans image de dos : Magic, One Piece, et cartes japonaises (dos différent) ;
- carte non trouvée sur la photo, ou un bord « non visible » ;
- carte sans cadre imprimé : centrage non mesurable, comme aujourd'hui.

## Étapes

**14a. Le moteur dans l'app, rien de visible.**
- `trouver.js` et `bord.js` : partie calcul déplacée dans `js/`, partie écran laissée dans `labo/`. Le labo charge les fichiers de l'app : un seul moteur, aucune copie.
- Nouveaux fichiers ajoutés à `tools/bump.mjs`, à la page et à `tests/decoupage_t.py`. OpenCV reste chargé à la demande, jamais à l'ouverture de l'app.
- `sw.js` : garder OpenCV après le premier téléchargement (usage hors ligne) ; cache `gleamvault-vNN` à incrémenter.
- Fin : `tests/trouver_mesure.py` donne les mêmes chiffres qu'avant ; l'ouverture de l'app ne télécharge rien de plus.

**14b. La marge ±.** Le nouveau moteur n'en donne pas, et le verdict en dépend.
- La régler sur le banc : elle doit contenir l'erreur de toutes les mesures vérifiables (pire cas 3,7), et rester petite sur les photos nettes.
- L'élargir selon ce qui est mesuré : bord faible, bord caché, image petite. Bas des étuis 02, 03 et 06 : illisible à l'œil, donc jamais une marge serrée.
- Fin : aucune mesure du banc hors de sa marge ; sinon « À vérifier ».

**14c. Le parcours.**
- Photo → « Mesure en cours » → carte redressée avec bord et cadre trouvés → Continuer. « Corriger à la main » ouvre les coins et les lignes actuels.
- Le bord trouvé peut être courbé, alors que l'éditeur utilise des lignes droites : choisir comment le montrer sans changer le chiffre mesuré.
- Premier usage : prévenir du téléchargement (≈ 4 Mo, une seule fois), avec une barre ou un message d'attente.
- Contrôles gardés : photo floue, reflet, biais, blanchiment. Verdict, liste à cocher et données enregistrées (`gc`) inchangés, donc `MIN_VERSION` aussi.
- Même moteur pour les photos du vendeur (Wishlist).
- Lignes par défaut à 6 mm (bordure non reconnue par l'ancien moteur) : le dire clairement, « Bordure non trouvée : place les lignes », au lieu de les présenter comme une mesure.

**14d. Essai et publication.**
- Essai par l'utilisateur sur son téléphone : temps complet (≤ 3 s par photo ; la recherche seule prenait 0,9 s), et 5 à 10 cartes, dont le Psykokwak.
- Contrôle complet à 0 point, puis accord avant `git push` sur `main`.

## Critères de fin

| Mesure | Seuil |
|---|---|
| Centrage chiffré sur le banc | ≥ 68 sur 69 |
| Écart de centrage | médian ≤ 2 points, ≤ 3 points sur 90 % |
| Mesures hors de leur marge ± | 0 |
| Mauvaise carte acceptée | 0 |
| Temps par photo sur le téléphone | ≤ 3 s, hors premier téléchargement |
| Ouverture de l'app | pas de téléchargement en plus |

## Photos utiles

- La photo d'origine du Psykokwak est **déjà au banc** (`etuis/01-psykokwak-toploader.jpg`, identique à celle renvoyée par l'utilisateur le 22 déc.). Nouveau moteur : G/D 48,3/51,7 et H/B 53,4/46,6 ; lecture à l'aveugle : 48,9/51,1 et 54,2/45,8. Ancien moteur : « sans bordure », coin haut gauche nettement hors de la carte. Bon cas de démonstration pour 14c.
- Il manque la même carte hors de l'étui : la seule façon de vérifier l'effet du toploader sur la mesure.

## Après

Lot 12 : supprimer les règles de l'ancien moteur devenues inutiles. Lot 13 : seuils estimés de CCC. Le scan n'est pas concerné par ce lot.

## RETEX

### 14a — le moteur dans l'app (23 déc. 2026, pas publiée)
- `js/trouver.js` (OpenCV, image officielle, recherche de la carte) et `js/bord.js` (vrai bord, centrage) sont dans l'app et chargés par le labo. `labo/trouver.js` ne garde que l'écran du labo ; `labo/bord.js` n'existe plus. Rien ne change à l'écran : aucun code de l'app n'appelle encore ces fichiers.
- Banc avant et après : résultats identiques ligne par ligne sur les six parties (hors temps) : 36/36 cartes trouvées, 0 mauvaise carte acceptée, centrage chiffré 68/69, écart médian 0,8 point, ≤ 3 points sur 65/68.
- Hors ligne : OpenCV est gardé dans un cache à part (`gv-opencv-…`), sinon chaque nouveau numéro de cache de l'app l'aurait fait retélécharger. Ce nom ne doit pas commencer par `gleamvault-` : `js/demarrage.js` prend le premier cache de ce nom pour celui de l'app. Test : `tests/sw_t.py`, partie 6.
- **Pour la 14c** : l'image du dos Pokémon est encore dans `labo/` (`LF_DOS`), que `sw.js` ne garde pas : la déplacer pour que le verso marche hors ligne. Pour l'image de secours, utiliser `scrydexId` de l'app (avec ses exceptions), pas `lfScrydex` du labo. `lfFree` est à appeler après chaque image officielle, sinon la mémoire d'OpenCV se remplit.

### 14b — la marge ± (23 déc. 2026, pas publiée)
- **Où** : `js/bord.js`, `leMarge` (réglages `LE_U`). `lfEdges` rend `u: {lr, tb}`, en points, une marge par sens ; `null` si un bord n'est pas visible. Rien ne change à l'écran.
- **Ce qui l'élargit** : les deux bords opposés en désaccord avec la taille connue de la carte (le signe commun des plus grosses erreurs), un autre bord plausible tout près de celui retenu, un bord faible, une image petite.

| Banc | Résultat | Seuil |
|---|---|---|
| Mesures hors de leur marge | **0 sur 68** (au plus près : 2,3 points pour ± 3,2) | 0 |
| Marge | médiane ± 3,9 ; quart le plus net ≤ ± 2,5 ; pire ± 12,2 (présentoir) | |
| Bas des étuis 02, 03, 06 (illisibles) | ± 8,3, ± 5,1, ± 6,7 | jamais serrée |
| Mêmes photos réduites, sombres ou ternes | 250 mesures : 3 hors marge, toutes sur le bas du verso du Noctali | |

- **Limite connue** (`MARGE_KO` dans le test ; levée par la 14e) : sur ce scan abîmé, le vrai bord disparaît et seule reste son ombre, 0,7 mm plus loin. Rien sur la photo ne le trahit : erreur de 4,7 à 4,9 points pour ± 2,2 à 2,7. Une photo très floue (essai à part, flou de 3 px) sort aussi de sa marge sur un Méga-Dracolosse : le contrôle « photo floue » de l'app reste donc nécessaire en 14c.
- **Ce que ça donne pour le verdict** : sur les 33 rectos, 3 « compatibles » PSA 10 et 26 à 29 « en limite » (selon le seuil 55/45 ou 60/40 encore à confirmer). C'est surtout la marge des étuis. À avoir en tête en 14c : la 2ᵉ photo (moyenne) et le conseil « sors la carte de l'étui » deviennent le vrai moyen d'obtenir une réponse nette.
- **Pour la 14c** : marge d'une face = `gcUcap(Math.max(u.lr, u.tb))` (garder une marge par sens ne change aucun résultat du banc, donc pas de changement des données). Reste à écrire la raison d'une marge large à l'écran (`gcWhy`).
- Tests : `python3 tests/trouver_mesure.py`, parties `comparer`, `marge` et `synth` ; fautes volontaires `accord` et `rival`.

### 14c-1 — le parcours depuis une fiche (23 déc. 2026, pas publiée)
- **Parcours** : photo → « Mesure en cours » → carte redressée, bord (trait plein) et cadre (pointillés), centrage et marge → Continuer. « Corriger à la main » ouvre les 4 lignes, posées sur la même mesure ; de là, « Retour aux coins » repasse par l'ancien moteur.
- **Bord courbé** : dessiné courbe. Les coins sont le croisement des 4 bords, et les largeurs de bordure mesurées deviennent les 4 lignes : même chiffre sur les deux écrans.
- **Premier usage** : téléchargement annoncé avant la photo, lancé quand on touche « Photo » ou « Importer » (jamais en ouvrant la fenêtre), puis message d'attente. Au bout de 30 s, ancien parcours ; le téléchargement continue pour la photo suivante.
- **Secours sans message** : hors ligne, image officielle illisible, carte non trouvée, bord non visible, carte sans cadre, verso japonais, Magic, One Piece.
- **Pokémon seulement pour l'instant** (confirmé par l'utilisateur le 23 déc.). Le brief laissait le recto Magic possible, mais aucune photo Magic n'est au banc pour le vérifier.
- **Inchangé** : biais, flou, reflet, blanchiment, verdict, données enregistrées (`MIN_VERSION` aussi). 2ᵉ photo : le nouveau moteur lit la carte à l'endroit même tournée, la moyenne en tient compte.
- **Bordure non trouvée par l'ancien moteur** : dit clairement, et la position de départ des lignes n'est « pas une mesure ».

| Les 36 photos par l'écran de l'app | Résultat |
|---|---|
| Mesurées sans rien placer | 33 |
| Centrage hors de sa marge | 0 |
| Refusées | 1 floue (verso OBF), 1 « reflet » (verso du Noctali) |
| Ancien parcours | 1 (Chochodile, bas non visible) |
| Temps par photo | ≈ 1 s en médiane sur le serveur ; téléphone à mesurer en 14d |

- **Pour la 14c-2** : photos du vendeur (`gcRefs` n'accepte que `GC.mode` `'main'`). Le « reflet » du Noctali est le blanc imprimé de la Pokéball : en photos du vendeur, ce contrôle ne bloque déjà plus ; à décider pour la carte en main.
- Tests : `python3 tests/gradation_t.py --only neuf` (hors ligne) et `python3 tests/trouver_mesure.py --only app` (vrai moteur).

### 14c-2 — photos du vendeur et faux reflet (23 déc. 2026, pas publiée)
- **Photos du vendeur (Wishlist)** : même moteur et même écran que depuis une fiche, mêmes secours sans message, téléchargement annoncé de la même façon. Résultat toujours « indicatif », jamais de 2ᵉ photo, données inchangées. « Reprendre une photo » y devient « Importer une autre photo ».
- **Blanc imprimé** (`gcHot`) : carte en main, le contrôle « reflet » est gardé, mais le blanc éclatant n'est compté que là où l'image officielle n'est pas blanche.

| Blanc inexpliqué par l'image officielle | Part de la carte |
|---|---|
| Les 36 photos du banc, telles quelles | 0 % (verso du Noctali : 4,4 % de blanc, tout imprimé) |
| Les mêmes avec un reflet ajouté (≈ 4,6 % de la carte) | de 0,64 à 4,8 % |
| Seuil de refus (`GC_HOT`) | 0,4 % |

- **Banc par l'écran de l'app** : 34 photos sur 36 mesurées sans rien placer, en main comme en photos du vendeur (33 avant), aucune hors de sa marge. Restent le verso OBF (flou) et le Chochodile (bas non visible, ancien parcours).
- **Limites** : les reflets du banc sont dessinés, pas photographiés ; un reflet posé entièrement sur une zone blanche de la carte n'est pas vu (le centrage n'en dépend pas).
- **À regarder en 14d** : la caméra guidée a son propre contrôle de reflet en direct, sans image officielle ; vérifier sur le téléphone que la photo automatique d'un verso part bien malgré le blanc de la Pokéball.
- Tests : `gradation_t.py --only neuf` (vendeur, vrai reflet, blanc imprimé ; sabotages `neuf sans vendeur`, `neuf blanc imprimé`, `neuf reflet accepté`) et `trouver_mesure.py --only app` (les deux parcours).

### 14d — essai et publication (23 déc. 2026, en cours)
- **Photo automatique du verso** : l'aperçu de la caméra prenait le blanc de la Pokéball pour un « reflet sur le numéro » (vu sur le verso du Noctali) et la photo ne partait jamais seule. L'aperçu compare maintenant à l'image officielle, comme après la photo (`gcLiveHot`, option `hot` de `scanLive`) ; vrai reflet toujours bloqué ; hors ligne ou sans image officielle, règles d'avant.
- Tests : `gradation_t.py --only neuf` (caméra : blanc imprimé, carte tournée, vrai reflet, hors ligne ; sabotages `neuf aperçu …`).
- Reste : essai de l'utilisateur sur son téléphone (temps par photo, 5 à 10 cartes dont le Psykokwak).
- **Essai du labo sur le téléphone de l'utilisateur (24 déc., v-198)** : ses 20 photos sont celles du banc `etuis/`, en 3000 × 4000 au lieu de 1659 × 2212. 20 reconnues sur 20, 39 centrages chiffrés sur 40 (bas du Chochodile « non visible », comme au banc). Écart avec `centrage.json` (36 mesures) : médian 0,8 point, 35 à 3 points ou moins, pire 3,7 (Victini, G/D). Temps : reconnaissance et bord 1,7 s en médiane, 3,9 s au pire ; carte déjà connue, calcul seul 0,3 à 0,9 s.
- **Pas encore prouvé** : le moteur a été réglé sur ces photos. Restent 5 cartes jamais photographiées (recto et verso, hors étui si possible, Psykokwak sans toploader) et, dans l'app, la photo automatique du verso et le temps complet.
- **2e essai du labo (25 déc., 16 photos, 10 cartes jamais au banc, rectos)** : 15 reconnues, toutes confirmées par l'utilisateur ou cohérentes, 30 centrages sur 30 chiffrés ; mesure seule 0,3 à 0,9 s ; marge ± 4,6 en médiane, 6,9 au pire. Ancien moteur : 8 refus, 8 « sans bordure ». Aucune mesure à l'œil pour juger la justesse ; deux cartes prises deux fois (MEP 101, 30ᵉ n° 132) : 1,3 point d'écart au plus. MEP 032 : 5 exemplaires différents, donc centrages différents.
- **Psykokwak sans toploader (25 déc., encore en pochette noire)** : G/D 47,5/52,5 et H/B 53,5/46,5, marge ± 2,2. Avec toploader : 48,3/51,7 et 53,0/47,0. Écart de 0,8 et 0,5 point : sur cette carte, le toploader ne fausse pas la mesure.
- **Verso en toploader (25 déc.)** : dos reconnu (ressemblance 0,92), G/D chiffré, mais **haut refusé (« taille ») alors qu'il est net** : pas de H/B, donc ancien parcours dans l'app. Cause et correction en 14e.
- **Restent pour valider le lot** : la 14e, puis dans l'app la photo automatique du verso et le temps complet.

### 14e — calage de l'image du dos (faite le 25 déc. 2026, v-199)
- **Cause** : `icons/dos-pokemon.webp` (600 × 825) est tirée d'une vraie carte usée ; reportée sur 63 × 88 mm, elle est trop haute. Somme des écarts haut + bas : + 1,20 mm sur le verso de l'utilisateur, + 0,75, + 0,54 et + 0,79 sur les trois versos du banc ; gauche + droite : entre − 0,09 et + 0,37. `LE.sum` refuse au-delà de 1 mm : la moitié de la tolérance est déjà mangée, et la marge ± du sens H/B est gonflée pour rien (± 4,9 à 7).
- **Essai (vrai moteur, hors navigateur)** : image rognée de quelques pixels en haut et en bas.

| Rogné, haut et bas | Verso de l'utilisateur | OBF | Noctali | Pikachu ASC |
|---|---|---|---|---|
| 0 px (aujourd'hui) | refusé | ± 6,6 | ± 4,9 | ± 7 |
| 3 px (0,32 mm) | mesuré, ± 5,2 | ± 1,8 | ± 6,6, bas mal placé | ± 2,1 |
| 4 px (0,43 mm) | mesuré, ± 4,1 | ± 2,2 | ± 3,6 | ± 1,6 |

- **À faire** : caler le dos (rognage ou facteur vertical) sur les versos du banc, sans toucher à `LE.sum` ; vérifier contre `centrage.json` (H/B lus à l'œil : OBF 51,0, Noctali 53,6, Pikachu ASC 52,6) ; vérifier aussi sur le verso de l'utilisateur, et sur 2 ou 3 autres dos récents s'il en envoie. Le dos sert aussi au contrôle des reflets (`gcHot`) : le revérifier.
- **Photo temporaire (demande de l'utilisateur, 25 déc.)** : `dos-toploader.jpg`, seule sur la branche `photos-14e-dos`. La lire dans un dossier temporaire (`git fetch origin photos-14e-dos`, puis `git show FETCH_HEAD:dos-toploader.jpg > /tmp/dos-toploader.jpg`). **Ne jamais la fusionner ni la copier dans `main`** ou une autre branche. Test permanent : versos du banc et cas fabriqué, pas cette photo. **Une fois la 14e finie, supprimer la branche** (`git push origin --delete photos-14e-dos`) et le dire à l'utilisateur.
- **Critère de fin** : verso de l'utilisateur chiffré dans les deux sens, aucun verso du banc hors de sa marge, rectos inchangés, contrôle complet à 0 point.
- **Fait** : `icons/dos-pokemon.webp` rognée de 4 px en haut et en bas (600 × 817). `LE.sum` et le code du moteur inchangés. Cache `gleamvault-v23` : `sw.js` garde cette image, sans nouveau numéro les téléphones garderaient l'ancienne. Empreinte du dos recalculée (`labo/empreintes.json`), haut et bas des versos décalés de 0,43 mm dans `bords.json` (mêmes bords sur la photo).

| H/B, mesuré (marge) | Avant | Après | Lu à l'œil |
|---|---|---|---|
| Verso de l'utilisateur | refusé | 47,1 (± 3,2) | — |
| OBF | 52,1 (± 6,6) | 51,8 (± 2,2) | 51,0 |
| Noctali | 54,1 (± 4,9) | 53,5 (± 3,3) | 53,6 |
| Pikachu ASC | 52,4 (± 7) | 52,4 (± 1,6) | 52,6 |

- **Dans l'écran de l'app**, verso de l'utilisateur : G/D 50,7/49,3, H/B 47,1/52,9, ± 4,8 (la marge affichée est celle de G/D, à cause du toploader). Rectos du banc identiques ligne par ligne ; `gcHot` revérifié (`neuf`, `app`).
- **Noctali abîmé** : l'ancienne image donnait trois H/B faux de 4,7 à 4,9 points pour ± 2,2 à 2,7 ; maintenant marge large (± 7,4) ou mesure refusée. L'exception `MARGE_KO` est supprimée. En échange, la partie `marge` compare à 0,1 point près, comme la partie `app` : G/D du Noctali terni, 1,73 pour ± 1,7.
- **Fragile** : à 3 px le bas du Noctali est mal placé, à 5 px il est refusé. Ne pas retoucher ce rognage sans relancer `comparer` et `marge`.
- Tests : `trouver_mesure.py`, partie `comparer` (versos chiffrés en H/B, ± 4,5 au plus) et `synth` (dos fabriqué à la découpe connue ; le liseré blanc usé du scan y est recouvert, sinon il fait un second bord).

### 14f — photo automatique, carte en main (25 déc. 2026, v-200)
- **Retour de l'utilisateur sur la v-199** : la photo du recto ne part pas toute seule. Son journal : « carte_bouge » pendant 6 et 10 s.
- **Cause** : le mouvement était jugé sur le contour, qui saute tout seul d'une image à l'autre (saut médian 2 % sur les étuis, carte immobile ; tolérance 1,5 %).
- **Correction** (`js/scan.js`, donc aussi le scan normal) : mouvement jugé sur l'image de la carte (`scanGrid`, `scanShift`), en vitesse (`SCAN_MOVE`, 20 % du petit côté par seconde, plafonnée à `SCAN_GAP` sur un téléphone lent). Contour qui saute au moment de la photo : coins non transmis, le scan les cherche sur la photo entière ; la gradation ne les utilisait déjà pas. Flou, reflet, placement, ½ s et 3 analyses : inchangés.

| 20 étuis du banc, fausse caméra, 5 s | Avant | Après |
|---|---|---|
| Carte posée : photo partie seule | 8 | 12 |
| Tenue en main (tremblement simulé) | 3 | 13 |
| Carte qui glisse ou qui bouge | 0 | 0 |

- **Restent bloquées** : 4 cartes « Incline moins » (Psykokwak, Victini, Élekable, Kyogre : photos réellement penchées de 7,7 à 8,5° pour 8° permis, l'aperçu en voit un peu plus) et 3 cartes au contour mal vu sur fond sombre (Méga-Lucario, les 2 Méga-Dracolosse) : la caméra utilise encore l'ancien moteur. Le déclencheur marche toujours.
- Tests : `scan_document_t.py --only direct` (tenue en main avec contour qui saute, carte qui glisse, téléphone lent) ; sabotages `main-contour`, `main-glisse`, `main-coins`.

### 14g — la caméra cherche la carte par son dessin (25 déc. 2026, v-201)
- **Retour de l'utilisateur sur la v-200** : photo partie seule, mais au bout de 55 s, raison la plus fréquente « pas_de_contour ».
- **Correction** : dès 1,2 s de caméra, si l'image est immobile et nette, la carte est cherchée par son dessin (`gcLiveFind`, `js/gradation.js` ; option `find` de `scanLive`, réglages `SCAN_SEEK`). La photo part seulement si c'est la bonne carte, entière, bien placée, nette et sans reflet, aux mêmes seuils qu'avant ; sinon le conseil vient de sa vraie position. Contour non vu : cadre en pointillés et « Place la carte dans le cadre et ne bouge plus ». Le contour, quand il est trouvé, déclenche toujours comme avant.
- **Sans image officielle ou hors ligne** (Magic, One Piece, verso japonais) : comme avant. Scan normal : pas concerné.
- **`SCAN_GAP` 200 → 120 ms** (scan normal aussi) : sur une carte peu contrastée, le mouvement mesuré plafonne vers 3 % ; sur un téléphone lent, une carte qui glisse pouvait passer pour immobile en v-200.
- **Journal** : « dessin : N essai(s), durée du dernier, trouvé ».

| 20 étuis du banc, fausse caméra, 5 s, tenue en main | Partie seule | Délai médian | Pire |
|---|---|---|---|
| v-200 | 13 | 0,7 s | 4,4 s |
| v-201 | 18 | 1,9 s | 3,1 s |
| v-201, téléphone lent simulé | 19 | 2,5 s | 4,0 s |

- Carte qui glisse ou qui bouge : 0 photo. Encore bloquées : photos penchées au-delà de 8° (Psykokwak, Kyogre). Règle des 8° inchangée ; elle date de l'ancien moteur, à revoir si l'utilisateur est encore gêné.
- Délais mesurés sur le serveur : à confirmer sur le téléphone.
- Tests : `gradation_t.py --only neuf` (contour jamais vu, autre carte, penchée, reflet, glissement, hors ligne, mémoire rendue ; sabotages `neuf dessin …`).

### 14h — bord juste refusé sur une carte décentrée en étui (à faire, diagnostic du 26 déc. 2026)
- Essai de l'utilisateur dans le labo (v-199) : Dracaufeu de la Collection Classique (`30th-c-001`), en toploader, tenu en main. Bonne carte reconnue parmi les réimpressions (6,4 s, ressemblance 0,65), H/B 49,4/50,6 ± 2,3, mais **droite « non visible » (« cadre »)**, donc pas de G/D.
- **Le moteur avait trouvé un bord à droite, à 0,82 mm hors du dessin. Lu à l'œil sur la capture, c'est le bon** : bordure d'environ 2,3 mm à gauche et 3,2 mm à droite, soit G/D ≈ 41/59 (± 2 à 3 points).
- **Cause** : `leChoose` refuse tout bord à plus de 0,7 mm hors du dessin (`LE.far`) dès qu'un double bord (étui) est vu quelque part. Ici, le côté gauche est décalé dans l'autre sens (+ 0,48) : la somme n'est que de − 0,34 mm, donc la taille de la carte est juste. C'est la carte qui est décentrée, pas le bord de l'étui.
- **Piste** : ne pas refuser quand le bord opposé confirme le décalage (somme proche de 0) et que le bord est net. À régler avec prudence : sur le Chochodile (`30th-147`), le bas est à − 0,82 et le haut à + 0,31, somme − 0,51, et c'est un **mauvais** bord (l'œil lit − 0,07 en bas, + 0,51 en haut, `centrage.json`) : il doit rester refusé. Les deux cas sont proches (− 0,34 contre − 0,51) : la somme seule ne suffira sans doute pas, regarder aussi s'il y a un autre bord plausible plus près du dessin.
- **Effet dans l'app** : même règle, donc même refus depuis la fiche. Les cartes les plus décentrées sont justement celles qu'il faut mesurer.
- **Critère de fin** : un cas fabriqué décentré de 0,8 mm avec cadre d'étui est chiffré ; aucun bord d'étui accepté sur les pièges existants ; les 69 centrages du banc inchangés ; contrôle complet à 0 point.
