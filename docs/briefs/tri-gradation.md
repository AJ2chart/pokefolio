# Gleamvault — brief « Tri avant gradation : trouver la carte par son illustration »

Écrit le 21 déc. 2026. Remplace les lots B et C du RETEX 2 (en pause) ; leurs points encore utiles sont repris au lot 11.

## Objectif

Aider à décider **si payer une gradation peut valoir le coup** pour une carte. L'app sert à éliminer les cartes sans chance et à signaler les paris risqués ; elle ne prédit pas une note.

- Priorité : la **carte en main**, qu'on peut rephotographier. Photos de vendeurs : seulement « À éviter » ou « À creuser ».
- Sociétés : **PSA, CCC, BGS, CGC**. PCA : secondaire, en mesure seule.
- Un seul moteur à terme pour le scan et la gradation, plus compact que l'actuel.

## Pourquoi changer de méthode

Le moteur actuel cherche les bords de la carte ; chaque nouveau fond, étui ou bordure demande une règle de plus (étuis : 20/20 mesurés, mais 12/20 contours justes). On cherche désormais **l'image de la carte** dans la photo : points communs entre image de référence et photo → homographie → position de la carte.

### Essai du 21 déc. (hors dépôt)

Modèle : `dracolosse-asc-recto-plein-cadre.jpg` redressée avec ses coins de référence, **pas une image officielle**. Cherchée dans les 6 autres photos de la même carte. Écart = coin le plus éloigné, en % de la hauteur de la carte.

| Photo | AKAZE | ORB |
|---|---|---|
| présentoir | 1,7 | 1,7 |
| fond sombre | 0,8 | 1,0 |
| fond blanc | 1,6 | 1,3 |
| plein cadre, capture | 0,8 | 0,8 |
| étui 03 | 1,3 | échec |
| étui 06 | 2,2 | 3,5 |

- **AKAZE retenu pour commencer.** ORB est environ 4 fois plus rapide mais échoue en étui.
- Vérifié dans Chrome avec `@techstark/opencv-js` **4.11.0-release.1** : mêmes écarts (0,8 à 2,3 %). La 5.0.0 n'a ni AKAZE ni SIFT ; la 4.11 n'a pas SIFT.
- Poids : 11,4 Mo, environ 3,9 Mo compressés.
- **Temps : 3 à 7 s par photo sur un serveur, trop lent.** Pistes : photo réduite, nombre de points plafonné, position grossière puis affinage local.
- **Le nombre de points communs ne suffit pas à confirmer la carte** : jusqu'à 80 sur une autre carte, 76 sur la bonne en étui sombre. Ajouter des contrôles de forme (quadrilatère convexe, proportions, points répartis sur toute la carte).

Réglages de l'essai : photo réduite à 1800 px, CLAHE 3 / 8 × 8, seuil AKAZE 0,0005, rapport 0,8, `findHomography` USAC_MAGSAC à 4 px.

## Lot 10 — Prototype dans le labo (l'app ne change pas)

**10a. Trouver.** Carte connue (choisie à la main dans le labo) → position dans la photo. Images de référence officielles. Verso : une image de dos par jeu.

- À vérifier **en premier** : le navigateur peut-il lire les pixels des images TCGdex, Scryfall et One Piece (CORS) ? Si non pour une source, s'arrêter et le dire avant de construire autour.
- OpenCV chargé seulement dans le labo, à la demande, version exacte et empreinte comme les autres bibliothèques. Pour le labo seulement : l'utilisateur l'avait écarté pour l'app le 2 déc. ; l'y mettre demandera son accord explicite.

**10b. Mesurer.** Deux positions distinctes :
- **l'impression** : cadre intérieur connu sur l'image de référence, reporté sur la photo par l'homographie ;
- **la découpe** : vrai bord cherché **sur la photo**, dans une bande de quelques mm autour de la position attendue.

Le bord n'est **jamais** déduit de l'image de référence : cela donnerait toujours environ 50/50. Bord invisible → « bord non visible », ligne à placer à la main, aucune note.

- **Affichage dans le labo** (demandé le 22 déc.) : vrai bord dans une couleur à part ; l'orange renommé « position approximative (dessin de la carte) ».

**10c. Reconnaître la carte automatiquement** (ajouté le 22 déc., à la demande de l'utilisateur) : la recherche à la main du labo ne doit pas arriver telle quelle dans l'app.
- Vérification ouverte depuis une fiche : carte déjà connue, rien à chercher.
- Sinon (annonce) : le scan propose quelques candidates, le nouveau moteur garde celle dont l'illustration correspond ; recherche à la main en secours seulement.
- **À mesurer en premier** : sur les 36 photos du banc (`cartes.json`), la bonne carte est-elle parmi les candidates du scan, étuis et annonces compris ? Pas encore testé ; sinon, trouver une autre façon de choisir les candidates.
- Critère proposé : bonne carte reconnue sans saisie sur ≥ 90 % des photos, 0 mauvaise carte acceptée.

**10d. Comparer** l'ancien et le nouveau moteur, côte à côte, sur toutes les photos de `tests/photos/retex2/` et `etuis/`.

### Critères de fin (seuils proposés par Claude)

| Mesure | Seuil |
|---|---|
| Cartes trouvées (coins à ≤ 2 %) | ≥ 90 %, et mieux que l'ancien moteur |
| Mauvaise carte acceptée | 0 |
| Écart de centrage avec la référence | médian ≤ 2 points, ≤ 3 points sur 90 % des photos |
| Temps sur le téléphone de l'utilisateur | ≤ 3 s par photo |

Les références sont placées à la main : ne pas régler le moteur plus finement que leur propre précision.

**Décision ensuite, avec l'utilisateur :** trouver et mesurer réussis → lot 11 ; trouver seulement → garder l'illustration pour trouver et la méthode actuelle pour mesurer ; échec → retirer OpenCV et reprendre le lot B du RETEX 2.

## Lot 11 — Verdict et rentabilité (après accord sur le lot 10)

**Verdict, par société et par note visée**
- **Non** : un défaut mesuré exclut la note.
- **À vérifier** : trop près du seuil compte tenu de la marge, ou photo insuffisante → demander une photo hors étui, à plat, sur fond uni contrasté.
- **Ça se tente** : rien d'éliminatoire (mesures + contrôle à l'œil des coins, bords et surface, recto et verso) **et** calcul favorable. Jamais avec le verso seul, jamais sur des photos de vendeur.

**Notes spéciales** : l'app dit « exclu » ou « pas exclu », jamais « probable ».

| Société | Note | Règle |
|---|---|---|
| BGS | Black Label | quatre sous-notes à 10 |
| BGS | 10 Pristine (Gold) | trois 10 et un 9,5, dans n'importe quelle catégorie |
| CGC | Pristine 10 | centrage 50/50 |
| CCC | 10 Black / 10 Gold | quatre 10 / trois 10 et un 9,5 ; pas de seuil de centrage publié → mesure seule |
| PSA | aucune | 10 = maximum |

- **À corriger** : `GRADE_CENTER.bgs.elite`, `bgs_gold` exige 50/50 et 55/45. Le 9,5 toléré peut être celui du centrage : la limite est celle du 9,5, soit **55/45 au recto, 60/40 au verso**.
- **À revérifier** : PSA 10 au recto. Plusieurs sources indiquent que la page officielle ne mentionne plus que 55/45 (et non « 55/45 à 60/40 »). Faire confirmer par l'utilisateur avant de changer la zone « Limite ».

**Rentabilité, prix saisis par l'utilisateur** (retirée le 10 déc. faute de source fiable de prix gradés ; aucune source automatique ici)
- Saisie : valeur brute, en 9, en 10, note spéciale (facultative), frais tout compris par société (mémorisés).
- Gain pour une note = valeur à cette note − valeur brute − frais.
- La décision repose sur le 9 et le 10 ; la note spéciale est un **bonus**.
- Textes : « Rentable dès 9 », « Rentable seulement avec un 10 », « Pari risqué : rentable seulement en Black Label », « Pas rentable, même avec un 10 ».

**Repris du RETEX 2** : verso seul jamais en vert (C1), vert réservé à la note maximale (C2), sens G/D (C3), lignes aimantées (B2), marge élargie si lignes à la main (B3).

## Lot 12 — Nettoyage

Une fois le nouveau moteur dans l'app et confirmé sur le téléphone : supprimer les règles de détection devenues inutiles dans `js/cardgeom.js` et `js/gradation.js`, puis choisir entre OpenCV complet, version allégée ou réécriture. Bilan attendu : lignes supprimées, poids téléchargé. Finir par un Contrôle béton.

## Photos à fournir par l'utilisateur (utile, pas bloquant)

- 3 ou 4 cartes « très lisibles » ignorées par l'app, en précisant scan ou gradation.
- 6 à 8 cartes récentes différentes, hors étui, à bordure argentée ou sombre, avec coins et lignes placés dans le labo.
- 2 ou 3 cartes vraiment sans bordure.

## RETEX

### 10a. Trouver (21 déc. 2026) : réussi

**Images lisibles par le navigateur (CORS)** : TCGdex oui, Scrydex (secours de l'app) oui, Scryfall oui ; **One Piece (`optcgapi.com`) non** → rien construit autour, choix à faire avec l'utilisateur (autre source, ou relais). Fichier OpenCV de jsDelivr identique à celui de npm (empreinte vérifiée).

**Méthode retenue** (`labo/trouver.js`) : AKAZE sur la photo réduite à 800 px et l'image à 360 × 495 → position grossière ; photo redressée dans le repère de l'image, points recherchés à moins de 11 px de leur place → position fine ; puis contrôles. Seuil AKAZE 0,002.

| Banc (36 photos, 29 avec coins de référence) | Résultat | Seuil |
|---|---|---|
| Cartes trouvées | 36/36 | |
| Coins à ≤ 2 % | 28/29 (la 29e, étui 06 : 2,2 %) ; ancien moteur 21/29 | ≥ 90 % |
| Mauvaise carte acceptée | 0 sur 1 404 essais (mêmes Pokémon et mêmes cadres compris) | 0 |
| Temps | 0,3 à 0,55 s sur le serveur ; 2 à 2,5 s processeur ralenti 4 fois (tout compris) ; **téléphone à mesurer** | ≤ 3 s |

- **Le contrôle qui compte est la ressemblance** : photo redressée comparée à l'image case par case, on garde le quart le moins ressemblant (bonnes ≥ 0,62, mauvaises ≤ 0,50). La médiane laissait passer une autre carte au même cadre (Noctali 32 pour Noctali 13 de Neo Discovery : 0,84).
- **Limite** : une carte réimprimée avec la même illustration (Zarbi [A] 14 et 33 de Neo Discovery) est acceptée ; la position reste juste.
- Sans image TCGdex : promos MEP (image Scrydex, utilisée par le labo) et Collection Classique 30ᵉ (numéros différents : pas proposée dans le labo, testée au banc).
- Dos Pokémon : `labo/dos-pokemon.webp`, tiré du scan du Noctali ; trouvé aussi sur les deux autres versos. **Carte réelle, donc centrage propre à elle : ne pas prendre son bord comme référence en 10b.** Dos Magic et One Piece : pas faits (aucune photo).
- Piège OpenCV.js 4.11 : AKAZE créé avec tous ses réglages plante près des bords ; créer sans argument puis `setThreshold`.
- Les coins rendus sont ceux de l'impression reportés sur la photo, pas la découpe : aucun centrage n'en est tiré.
- **Téléphone de l'utilisateur (22 déc.)** : 0,9 s sur `dracolosse-asc-recto-plein-cadre.jpg` (1 photo), mêmes points et même ressemblance que le banc.
- **Remarque de l'utilisateur (22 déc.)** : l'orange ne suit pas exactement la carte. Vérifié sur cette photo : à l'intérieur du vrai bord sur les quatre côtés, jusqu'à 0,5 mm (≈ 8 points de centrage si un seul côté est faux) ; normal, c'est l'impression et non la découpe → 10b.
- Test : `python3 tests/trouver_mesure.py` (réseau la première fois, ≈ 1 min).

### 10b. Mesurer (22 déc. 2026) : réussi, à confirmer par l'utilisateur

**Méthode** (`labo/bord.js`, sans OpenCV, ≈ 65 ms par photo sur le serveur) : chaque côté est redressé en bande ; le décalage local du dessin y est mesuré par ressemblance avec l'image officielle, puis le bord est cherché comme une courbe douce à moins de 2 mm. Centrage = cadre imprimé de l'image officielle reporté sur la photo − vrai bord.

| Banc | Résultat |
|---|---|
| Bords tracés (36 photos, 144 côtés) | 143, contrôlés un par un sur agrandissement (`bords.json`) ; bas du Chochodile en étui : « non visible » |
| Cartes fabriquées, découpe décalée de 0 à 0,6 mm (`synth`) | bord retrouvé à ≈ 0,1 mm, G/D à ≈ 1 point |
| Écart avec les lignes placées à la main (32 mesures) | médian 2,0 points ; ≤ 3 points : 20/32, **sous le seuil de 90 %** |

- **À trancher en 10d** : les plus grands écarts viennent surtout de références placées à la main sur une ombre ou sur le cadre noir de l'étui (Méga-Dracolosse 2 : 14 points ; fond blanc : le « bord » du bas était l'ombre). Références à refaire avec le vrai bord sous les yeux avant de juger le seuil.
- **Le bord est souvent courbé** (objectif, carte bombée), jusqu'à ≈ 1 mm : quatre droites entre des coins ne suffisent pas.
- **Garder le bord le plus à l'intérieur**, pas le plus contrasté : ombre, cadre noir et étui sont toujours plus loin et souvent plus nets. Les contrastes sont comparés en logarithme, sinon une carte sombre sur fond noir est perdue.
- **La taille imprimée sert de garde-fou**, jamais de mesure : deux côtés opposés trop loin du dessin → « non visible ».
- **Limites** : bordure gravée d'un trait franc à moins de 0,5 mm du bord, jamais vue sur le banc, serait prise pour le bord ; bas des étuis sur fond brun, bord faible (mesuré, mais le moins sûr) ; pas de marge ± affichée ; carte sans cadre imprimé : bord tracé, centrage non mesurable (aucune au banc).
- `bords.json` vient de la mesure elle-même, contrôlée à l'œil par Claude : il protège des régressions, la preuve indépendante est `synth`.
- Test : `python3 tests/trouver_mesure.py` (parties `bonnes`, `synth`, `labo`).

### 10c. Reconnaître la carte automatiquement (22 déc. 2026) : réussi, à confirmer sur le téléphone

**Mesure de départ : le scan actuel ne suffit pas.** Sur les 36 photos, il ouvre la bonne carte environ 7 fois. Texte illisible sous plastique, contour parfois faux, et aucune empreinte pour les promos MEP (pas d'image sur TCGdex).

**Méthode** (`labo/reconnaitre.js`), sans lecture de texte :
1. empreinte d'image du scan calculée pour 144 cadres autour du contour du moteur actuel, comparée à toutes les cartes FR ;
2. si rien n'est prouvé, empreinte cherchée à toutes les places et tailles dans la photo, sans contour ;
3. les candidates (3 + 3, puis 12) sont vérifiées par l'illustration (moteur du 10a, seuils inchangés) : seule une carte acceptée là est annoncée.

| Banc (36 photos) | Résultat | Seuil |
|---|---|---|
| Reconnues sans rien taper | 33/36 (92 %) : 32 par le contour, 1 par la recherche partout | ≥ 90 % |
| Mauvaise carte annoncée | 0 | 0 |
| Vraie carte retirée des empreintes | 35 « non reconnue », 1 réimpression à la même illustration (Métalosse 2005 pour la Collection Classique) | 0 |
| Temps | ≈ 1,2 s en médiane sur le serveur, 3 à 5 s quand le secours sert ; **téléphone à mesurer** | ≤ 3 s |

- **Non reconnues** : Dracaufeu OBF (2 photos) et le présentoir, reflets holo qui changent les clairs et les sombres. Même avec les coins de référence (connus pour 2 des 3), l'empreinte ne met pas la bonne carte dans les 6 premières. Piste non essayée : le numéro, lu une fois sur ces trois photos (« 215/197 »).
- **Ce qui compte est de décaler le cadre**, pas d'avoir un contour exact : un contour refusé (« étui ») suffit.
- **Promos** : `labo/empreintes.json` (≈ 2 050 cartes FR sans image TCGdex, promos MEP comprises), fabriqué par `tools/empreintes-labo.mjs`, à relancer à la main après de nouvelles promos. Le mettre dans la tâche de nuit améliorerait aussi le scan de l'app : à décider avec l'utilisateur.
- **Limites** : cartes FR seulement (les japonaises à illustration propre ne sont pas dans les tables chargées), carte à peu près droite dans la photo (pas couchée ni à l'envers), réimpression à la même illustration à départager avec le numéro (proposée à côté quand elle est aussi acceptée).
- Depuis une fiche, la carte est déjà connue : rien à faire dans le labo, à brancher au passage dans l'app.
- Test : `python3 tests/trouver_mesure.py --only reco` (et `labo`).

### 10d. Comparer l'ancien et le nouveau moteur (22 déc. 2026) : seuils tenus, temps complet à mesurer sur le téléphone

**Références refaites** (`tests/photos/retex2/centrage.json`) : vrai bord et cadre imprimé des 36 photos lus à l'œil par Claude, à l'aveugle (agrandissements sans aucun tracé, règle décalée au hasard sur chaque côté, lectures enregistrées avant de regarder les moteurs, aucune retouchée ensuite). Bas illisible sur 3 étuis (02, 03, 06), donc hors comparaison : 33 photos pour les coins, 69 mesures de centrage.

| 36 photos | Ancien moteur | Nouveau moteur | Seuil |
|---|---|---|---|
| Coins à ≤ 2 % | 21/33 (64 %) | **33/33** | ≥ 90 %, mieux que l'ancien |
| Côtés dont le bord est à ≤ 0,3 mm | 91/125 | **140/140** | |
| Centrage chiffré | 10/69 | **68/69** | |
| Écart de centrage médian | 0,7 pt (sur 10) | **0,8 pt** (sur 68) | ≤ 2 |
| Écart ≤ 3 points | 7/10, pire 20,9 | **65/68 (96 %), pire 3,7** | 90 % |
| Mauvaise carte acceptée | sans objet | **0** | 0 |
| Temps sur le serveur (trouver + mesurer) | ≈ 0,5 s | ≈ 0,4 s, plus ≈ 1 s s'il faut reconnaître la carte | ≤ 3 s sur le téléphone |

- **L'ancien moteur ne chiffre presque rien** : 27 photos « sans bordure » (bordure argentée ou sombre non vue, lignes par défaut) et 4 refusées. Quand il voit la bordure, il est aussi juste que le nouveau, sauf contour faux (Élekable : 20,9 points).
- **Le contour de l'ancien est un peu plus fin quand il est juste** (étuis nets : 0,1 à 0,2 % contre 0,5 à 0,8 % pour le nouveau) : les coins du nouveau sont ceux du dessin, pas de la découpe. Le bord qui sert au centrage, lui, est juste.
- **Les anciennes lignes placées à la main** s'écartent des nouvelles références de 1,5 point en médiane, mais de 15 points pour Méga-Dracolosse 2 (cadre noir de l'étui pris pour la carte) : l'écart de 20/32 du 10b venait surtout d'elles.
- **Plus grands écarts du nouveau** : Victini G/D 3,7, Pharamp G/D 3,4, Dracaufeu OBF H/B 3,3 points ; proches de la précision de la lecture (0,1 mm ≈ 1 à 2 points).
- **Limites** : lecteur unique (Claude), qui avait développé le moteur ; les agrandissements sont redressés avec la position du nouveau moteur (sans son bord ni son centrage). Bas de 3 étuis chiffré par le nouveau moteur sans qu'on puisse le vérifier : il faudra une marge ± ou « à vérifier » pour ces bords faibles (lot 11). Cartes Pokémon seulement, et surtout des cartes récentes.
- **Proposition, à décider par l'utilisateur** : « trouver et mesurer réussis » → lot 11, puis passage du nouveau moteur dans l'app (OpenCV, ≈ 4 Mo à télécharger la première fois : accord explicite nécessaire). Avant : images One Piece (10a) et temps complet sur le téléphone.
- Test : `python3 tests/trouver_mesure.py --only comparer` (tableau photo par photo).

### 11a. Rentabilité, BGS Gold, notes spéciales (22 déc. 2026) : fait, publié en v-196

- **Où** : fiche d'une carte possédée non gradée, « 💶 Rentabilité » ; conclusion rappelée sur la fiche. Rien en Mode Safe, ni pour une carte gradée ou de la Wishlist.
- **Saisie** : une société à la fois (les prix d'un PSA 10 et d'un CCC 10 diffèrent) ; valeur brute proposée d'après le prix de l'app. Prix gardés sur l'exemplaire (`e.rent`, synchronisé, gardé tel quel par les anciennes versions : `MIN_VERSION` inchangée) ; frais gardés sur l'appareil (`settings.gradFees`, comme les autres réglages).
- **Écart avec le brief** : chez BGS, la décision repose sur le 9 et le **9,5**, car son 10 est déjà une note spéciale (Gold ou Black Label). À confirmer par l'utilisateur.
- Aucune conclusion s'il manque un prix ou les frais ; une note moins chère qu'une note plus basse → « vérifie tes prix » ; gain nul = pas rentable.
- **Notes spéciales** : « exclue par le centrage » seulement si toute la fourchette de mesure dépasse la limite ; CCC sans seuil publié, donc jamais exclue.
- Le calcul ne tient pas encore compte de la mesure (une note exclue par le centrage peut être annoncée rentable ; l'écran dit que le calcul ne dit pas si la carte peut avoir la note) : **à relier en 11b**.
- **Défaut trouvé au passage** : sur téléphone, une petite fenêtre plus haute que l'écran (clavier ouvert) avait son haut hors d'atteinte ; corrigé pour toutes (`.modal.sm`).
- Tests : `python3 tests/rentabilite_t.py`, `python3 tests/gradation_t.py --only bareme`.

### 11b. Verdict (22 déc. 2026) : fait, publié en v-197

- **Où** : résultat de la vérification (une ligne par société, à jour dès qu'on coche la liste), calcul de rentabilité, fiche. Wishlist : « PSA 10 : À éviter / À creuser », sur la mesure seule (pas de prix saisis). Caché en Mode Safe, comme la rentabilité.
- **Règle** : la note jugée est la plus basse qui soit rentable. Non : pas rentable, ou exclue par toute la fourchette de mesure. Ça se tente : recto et verso dans la limite, aucun blanchiment repéré, liste cochée, calcul favorable. Tout le reste : À vérifier, avec la raison.
- **Choix de Claude, à confirmer** : « pas rentable » donne Non (le brief ne parlait que des défauts) ; CCC jamais « Ça se tente » (aucun seuil publié) ; rentable seulement en note spéciale = À vérifier au mieux ; photo de biais hors limite = À vérifier, pas Non.
- **BGS** : le barème est celui de la sous-note, et une note finale 9,5 tolère une sous-note 9 (connaissance de Claude, pas relue sur la page officielle) : exclue seulement si le seuil de la note d'en dessous est dépassé aussi.
- **C1** : une carte sans bordure (verso seul) n'est plus jamais « Candidate » : une pastille ★ existante peut redevenir « À vérifier ». **C2** : vert pour la note maximale seulement. **C3** : gauche et haut affichés en premier (l'app mettait le plus grand côté devant).
- **B2** : ligne collée au bord net à moins de 0,6 mm quand on lève le doigt ; −/+ et clavier libres. **B3** : marge d'au moins 0,1 mm d'erreur de placement (≈ ± 1,7 avec des bordures de 3 mm, ± 3 avec 1,7 mm).
- **Moteur** : l'app mesure toujours avec l'ancien (le nouveau demande OpenCV, accord à part) ; le verdict fonctionnera sans changement avec le nouveau.
- **Relevé au passage, pas corrigé** : 4 sabotages de `gradation_t.py` visent du code qui a changé depuis (conseil muet, vendeur grossier, reflet accepté, coins sautés) : à remettre à jour au prochain Contrôle béton.
- Tests : `python3 tests/rentabilite_t.py --only verdict`, `python3 tests/gradation_t.py --only lignes`.
