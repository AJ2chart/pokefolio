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
