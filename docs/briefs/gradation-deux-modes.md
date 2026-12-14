# Gradation : deux modes et précision

Brief de chantier. Décisions prises le 10 déc. 2026, mises à jour le 13 déc. 2026 (CCC : mesure seule). À lire avec `docs/briefs/gradation-centrage.md` (décisions du 1er et du 6 déc.). Base : v-181.

**But :** une mesure du centrage recto et verso la plus proche possible de la note réelle, dans deux situations d'usage, sans alourdir la gradation pour l'utilisateur.

## 1. Périmètre

- **Gradation uniquement.** Le scan simple n'est pas touché (pas de guidage, pas de changement de seuil).
- **Deux entrées, un même moteur de mesure** (détection des 4 coins, redressement, centrage, fourchette d'incertitude). Les noms « en main » et « photo fournie » sont internes au projet : l'interface parle des actions de l'utilisateur.
  - **Collection → « Vérifier pour la gradation »** dans l'onglet « Cet exemplaire » (existant). Carte en main : guidage de la prise, palier de qualité du téléphone, pastille « Candidate » possible selon la société visée.
  - **Wishlist → nouvelle section « Vérifier pour la gradation »**. Photos fournies par le vendeur : import recto et verso, checklist à envoyer au vendeur, résultat toujours « indicatif », jamais de pastille « Candidate ».
- **Hors périmètre :** capteur d'orientation du téléphone (écarté, le guidage passe par les coins détectés), vidéo (écartée), guidage pour le scan simple, calcul de rentabilité (retiré : pas de comparaison fiable des prix des cartes gradées).

## 2. Principes

- **Une photo par face** dans le cas normal. Une deuxième photo n'est proposée qu'en « Limite ».
- **Deuxième photo à 180°** : sert à annuler le biais systématique (moyenne des deux mesures). Pas de vidéo, pas d'inclinaison comme méthode de mesure.
- **Ne jamais bloquer.** Deux tentatives au maximum par face, puis on garde la meilleure. Pas de boucle de reprises imposée. Le bouton « Reprendre » reste disponible sans être mis en avant.
- **Résultat honnête.** Fourchette affichée (ex. « 53/47 ± 0,8 »). Pastille « Candidate » seulement si **toute** la fourchette passe le seuil de la société visée, sinon « Limite ». Une mesure impossible (flou, cadrage coupé, reflet fort) ne donne aucun chiffre, avec un message clair.
- **Aucune photo gardée, aucune vidéo, rien d'envoyé.** L'analyse se fait sur l'appareil. Textes FR et EN.
- **Seuils : le plus strict par défaut.** Quand les sources se contredisent, la valeur la plus stricte sert pour la pastille « Candidate » jusqu'à vérification officielle.

## 3. Parcours en main (Collection)

1. **Conseils de pose, une fois par session** : carte à plat, fond uni, lumière diffuse, pas de reflet. Passables d'un tap. Réutilise les pictogrammes de `scanHelp`. Premier usage seulement.
2. **Guidage en direct** sur les 4 coins détectés (`cgDetect`). Messages dans cet ordre, chacun n'apparaît que si le précédent est satisfait : « cadre détecté » → « centre la carte » → « incline moins » ou « recule un peu » (carte à environ 70 % de l'image) → « ne bouge pas » → prise. Déclenchement après `SCAN_STILL_N` analyses stables.
3. **Palier de qualité du téléphone** (bon / moyen / faible), calculé dès la première image avec `cgQuality`. Chaque palier a sa tolérance : fourchette et seuil « Candidate » en conséquence. Un téléphone modeste n'est pas refusé, sa fourchette est simplement plus large.
4. **Résultat** : fourchette, palier, « Limite » si besoin, proposition de deuxième photo (180°) seulement dans ce cas.

## 4. Parcours photo fournie (Wishlist)

1. Import des photos recto et verso de l'annonce ou du vendeur.
2. Checklist affichée à envoyer au vendeur : recto et verso, à plat, fond uni, sans flash, carte entière dans le cadre.
3. Même détection et redressement que le mode en main.
4. Si la mesure est impossible, message clair, aucun chiffre.
5. Résultat toujours étiqueté « indicatif ».

## 5. Budget de temps pour l'utilisateur

- **Premier usage** : environ 60 secondes par carte, conseils compris.
- **Ensuite** : environ 30 à 45 secondes pour les deux faces.
- Ce budget concerne le temps de l'utilisateur. Le temps de calcul sur téléphone ralenti ×6 se mesure à part.
- Indicateurs à suivre : temps moyen par carte, nombre moyen de photos par carte (viser environ 1,2), taux d'abandon de la fonction.

## 6. Sociétés de notation et barème

- **PSA, CGC, BGS** : seuils de centrage chiffrés, barème `GRADE_CENTER` (daté). Pastille « Candidate » possible.
- **CCC** : **mesure seule**, sans pastille « Candidate ». La grille officielle (cccgrading.com, page « grading-scale ») ne donne aucun ratio de centrage : le centrage y est noté sur une échelle de 8 à 10, sans découpage recto/verso ni gauche/droite. L'app affiche le centrage mesuré avec la mention « CCC ne publie pas de seuil chiffré ». Aucune estimation de note CCC à partir d'un barème interne.
- **Libellés CCC** (FR / EN) : Black Label 10 (Parfait / Pristine), Gold Label 10 (Parfait / Pristine), Gem Mint 9,5 et 10 (Neuf+ / Gem Mint), Mint 9 (Neuf / Mint), Off-centered sous 8. Les libellés 8,5 à 1 ne sont **pas encore vérifiés** : ne pas les intégrer avant vérification.
- **Ne pas ajouter** TAG et SGC pour l'instant.
- **Règle de saisie :** chaque seuil vient d'une page officielle, avec la date de vérification notée dans le barème. Pas de valeur tirée de blogs.
- **Divergences tranchées le 13 déc. 2026** sur les textes officiels relevés le 1er déc. (cités dans `GRADE_CENTER`, contrôlés par `--only bareme`) :
  - PSA 10 : recto « approximately 55/45 to 60/40 » (c'est une plage) : 55/45 pour « Candidate », 55/45 à 60/40 en « Limite » ; verso 75/25.
  - CGC Pristine 10 : « The centering is 50/50 » au recto ; verso non chiffré par CGC. Gem Mint 10 : 55/45, verso 75/25.
  - BGS 10 Pristine : « 50/50 all around on front. 55/45 or better on back. »
  - À relire sur les pages officielles juste avant la publication (elles refusent les robots, donc relecture par l'utilisateur).
- **Choix de société :** la pastille « Candidate » vise une société choisie (décision de produit, à confirmer). Les cibles plus strictes déjà prévues (CGC Pristine, BGS Pristine et Black Label) restent affichées à côté.

## 7. Étapes techniques, dans l'ordre

Chaque étape doit baisser l'erreur sur le banc sans en faire monter une autre.

**Étape 0 : banc de mesure (en premier)**
- Biais contrôlés : inclinaison 0, 3, 6 et 10°, carte décentrée, distorsion d'objectif.
- Profils de téléphone issus de trois appareils (entrée de gamme récent, milieu de gamme, haut de gamme), avec flou et bruit.
- Photos « de vendeur » réalistes : inclinées, recadrées, compressées.
- ~~Vérification des seuils PSA, CGC et BGS sur leurs pages officielles.~~ Fait le 13 déc. sur les textes officiels du 1er déc. (voir § 6).
- Vérification des libellés CCC 8,5 à 1 sur la page officielle CCC.
- Référence : v-164 et v-167 notées dans la section RETEX.

**Étape 1 : guidage de la prise** (mode en main), avec test permanent sur la caméra factice.

**Étape 2 : seuil de la zone verte**, en degrés, réglé sur le banc. Plus strict que l'alerte du scan (± 12°), qui reste inchangée.

**Étape 3 : incertitude calculée** par face. « Candidate » ou « Limite ». Critère : aucune « Candidate » sur le banc quand la fourchette touche le seuil. CCC reste en mesure seule.

**Étape 4 : redressement à 24 px/mm**, seulement si la photo source a assez de pixels sur la carte. Gardé si le gain est réel sur le banc, retiré sinon. → **13 déc. : 24 px/mm écarté, photo lue jusqu'à 4000 px à la place** (RETEX).

**Étape 5 : bord extérieur mesuré** sur la carte redressée, comme le cadre intérieur. → **13 déc. : non gardé tel quel (validé), repris dans l'étape 6** (RETEX).

**Étape 6 : distorsion de l'objectif** : comparaison du haut, du milieu et du bas. Si l'écart dépasse l'incertitude : fourchette élargie et conseil « Recule un peu et zoome ×2 ». Dans ce cas seulement, essayer le bord extérieur mesuré de l'étape 5 (gardé seulement s'il baisse l'erreur du groupe « distorsion » sans en faire monter une autre). Le zoom ×2 rétrécit le champ : `gcTilt` lirait environ la moitié de l'inclinaison (voir étape 2).

**Étape 7 : deuxième photo à 180°**, seulement en « Limite ». Moyenne des deux mesures. → **13 déc. : fait, non publié** (RETEX).

**Étape 8 : blanchiment au recto** (même méthode que le verso, `gcWhitening`). → **13 déc. : fait, non publié** (RETEX).

**Étape 9 : comparaison avec les vraies notes** : champ facultatif « Centrage indiqué par la société », écart moyen affiché à partir de 3 cartes. Trois cartes gradées réelles servent de premier jeu de validation. → **14 déc. : partie app faite, non publiée ; jeu de validation en attente de cartes mesurables** (RETEX).

**Étape 10 : mode photo fournie** (Wishlist) : section, import, checklist, libellés « indicatif ». → **14 déc. : coupée en 10a (moteur : photos de vendeur recadrées serré, fait, non publié) et 10b (section Wishlist, fait, non publié)** (RETEX).

**Étape 11 : CCC en mesure seule** : mesure affichée, mention « CCC ne publie pas de seuil chiffré », aucune pastille « Candidate », libellés CCC intégrés une fois vérifiés (étape 0). → **14 déc. : fait, non publié ; libellés CCC toujours en attente** (RETEX).

## 8. Tests et fin de chantier

- Test `--only precision` : erreur maximale ≤ 0,5 point sur photos nettes, ≤ 1 point avec distorsion d'objectif.
- « Candidate » jamais affichée quand la fourchette touche le seuil.
- CCC : jamais de pastille « Candidate », mention « pas de seuil chiffré » affichée.
- Deuxième photo proposée seulement en « Limite », moyenne correcte, mesures incohérentes → message.
- Test permanent du guidage sur caméra factice.
- Tests des deux modes (carte en main et photo fournie), dont la mesure impossible.
- Contrôle béton complet (`python3 tests/controle_beton.py`), captures sur 320, 412 et 1366 px, en clair et en sombre, FR et EN.
- Test sur téléphone ralenti ×6, sur Android et sur iOS (la caméra du navigateur diffère).
- Accord de l'utilisateur **avant** `git push` sur `main`.
- Ligne datée dans `docs/decisions.md` pour chaque choix tranché.

## 9. Contraintes

- Aucune photo gardée, aucune vidéo, aucune bibliothèque nouvelle. CSP inchangée. Aucun `on…=`.
- Barèmes datés (`GRADE_CENTER`) modifiés seulement avec une source officielle et une date.

## 10. Points ouverts

1. **Libellés CCC 8,5 à 1** : à vérifier sur la page officielle avant intégration (étape 0).
2. ~~**Seuils divergents** de PSA, CGC (et BGS à confirmer)~~ : **fermé le 13 déc.**, tranché sur les textes officiels du 1er déc. (§ 6).
3. **Choix de société** pour la pastille « Candidate » : un choix explicite ou un affichage pour chacune.
4. **Tolérance acceptable** pour l'utilisateur : zone verte **validée à 8° le 13 déc.** ; « Limite » : décision de produit encore ouverte.
5. **Budget de 60 s** au premier usage : à valider sur le banc et en test réel.

## RETEX

_Référence v-164 et v-167 du banc, puis retours à noter ici (date, ce qui a marché ou pas)._

**13 déc. 2026 — Étape 0, banc de précision (`python3 tests/gradation_t.py --only precision`, ≈ 50 s)**
- 84 photos fabriquées, 3 jeux, recto et verso, centrages de 50/50 à 70/30 sur les deux axes. Groupes : nettes (de face, haut de gamme) ; appareil incliné de 3, 6 et 10° (vrai modèle de caméra, carte à 70 % de la photo) ; distorsion en barillet de 2 et 4 % ; trois profils de téléphone (définition, flou, grain, JPEG 92 / 85 / 75) ; photos « de vendeur » (750 × 1000, JPEG 60, inclinées, recadrées serré ou carte petite et décalée).
- Erreur = écart entre le centrage mesuré et le vrai, en points, sur gauche/droite et haut/bas.
- v-164 et v-167 donnent **exactement les mêmes chiffres** : la mesure automatique n'a pas changé entre les deux (v-165 l'a seulement coupée en « coins » puis « mesure » ; v-166 et v-167 ont touché l'outil des coins et des lignes à la main). Le code de mesure de v-181 est le même aussi.

| Groupe | Photos | Erreur moyenne | Erreur maximale | Mesures impossibles |
|---|---|---|---|---|
| Nettes | 24 | 0,26 | 0,7 | 0 |
| Inclinaison 3 / 6 / 10° | 18 | 0,27 | 0,8 | 0 |
| Distorsion d'objectif | 12 | 0,35 | 1,0 | 0 |
| Téléphone haut de gamme | 6 | 0,27 | 0,6 | 0 |
| Téléphone milieu de gamme | 6 | 0,36 | 1,0 | 0 |
| Téléphone entrée de gamme | 6 | 0,37 | 1,0 | 0 |
| Photos de vendeur | 12 | 0,47 | 1,0 | 6 |
| **Tout** | **84** | **0,31** | **1,0** | **6** |

- Objectif du § 8 : nettes ≤ 0,5 → **pas encore** (0,7) ; distorsion ≤ 1 → atteint de justesse (1,0).
- **Constat pour le mode photo fournie** : 6 photos de vendeur sur 12 (toutes celles recadrées serré, carte à ≈ 86 % de la photo) sont refusées à tort : 5 « sors-la de son étui », 1 « recule un peu ». Les 6 autres (carte plus petite) sont mesurées. À traiter à l'étape 10 : une photo de vendeur ne peut pas être reprise.
- Ces chiffres sont la référence `PREC_REF` du test : une étape ne doit faire monter aucune erreur moyenne (+ 0,15 toléré) ni maximale (+ 0,3), ni le nombre de mesures impossibles. Sabotage du calcul du ratio (`--selftest --only precision`) : détecté.
- Seuils PSA, CGC, BGS : le 13 déc., les pages officielles refusent la lecture automatique (403, anti-robots) ; tranchés sur les textes officiels relevés le 1er déc. et déjà cités dans le code (§ 6, point ouvert 2 fermé).
- Reste de l'étape 0 : libellés CCC 8,5 à 1 (le site CCC n'est pas joignable depuis l'environnement de Claude Code : à autoriser ou à relever par l'utilisateur) ; photos de vrais téléphones pour caler les trois profils.

**13 déc. 2026 — Étape 1, guidage de la prise (non publié)**
- `gcGuide` (`js/gradation.js`) lit les 4 coins trouvés sur l'aperçu et donne le premier conseil non satisfait : « Cadre détecté : centre la carte » (centre du contour à plus de 8 % du centre de l'image) → « Incline moins : tiens le téléphone à plat au-dessus de la carte » (seuil provisoire = alerte de biais `gcSkew`, 12° / côtés × 1,15, à rendre plus strict à l'étape 2) ou « Recule un peu » / « Approche un peu » (carte hors de 50 à 85 % de la photo) → « Ne bouge plus… » → photo automatique après `SCAN_STILL_N` analyses stables (inchangé).
- Branché sur la caméra guidée commune par une option `guide` de `scanLive` : seule la gradation la passe, le scan simple n'est pas guidé (vérifié sur la caméra factice). Tant qu'un conseil s'affiche, pas de photo automatique ; le déclencheur reste utilisable (jamais bloquer). Le conseil est noté dans le journal du scan (`guide_center`, `guide_tilt`…), sans image.
- Tests permanents (`--only camera`, caméra factice) : décentrée et inclinée → « centre » d'abord ; inclinée ; trop près ; trop loin ; bonne pose → photo automatique mesurée à ± 1 ; scan simple décentré → photo sans conseil. Sabotages : guidage absent, ordre inversé, guidage appliqué au scan : attrapés.
- Pas encore fait (hors étape 1) : conseils de pose une fois par session (§ 3.1) et palier de qualité du téléphone (§ 3.3).

**13 déc. 2026 — Étape 2, seuil de la zone verte (non publié)**
- `gcTilt` (`js/gradation.js`) : inclinaison du téléphone en degrés d'après les 4 coins (points de fuite des côtés → normale à la carte), caméra supposée de champ `GC_FOV` = 66° sur le grand côté. Sur l'aperçu de 360 px du direct, l'estimation tient à ± 0,1° quand le téléphone a bien ce champ.
- Balayage du banc de 0 à 22°, 12 photos par angle (3 jeux, recto et verso, carte à 60 et 75 %) :

| Inclinaison vraie | Haut de gamme : erreur moy. / max | Entrée de gamme + barillet 3 % : moy. / max | Lu par un téléphone de 55° | Lu par un téléphone de 78° | Alerte de biais (12 photos) |
|---|---|---|---|---|---|
| 0° | 0,26 / 0,6 | 0,30 / 0,9 | 0° | 0° | 0 |
| 4° | 0,24 / 0,5 | 0,36 / 0,9 | 3,2° | 4,9° | 0 |
| 8° | 0,27 / 0,8 | 0,37 / 0,9 | 6,4° | 10,0° | 0 |
| 10° | 0,30 / 0,7 | 0,33 / 0,7 | 8,1° | 12,4° | 3 |
| 12° | 0,27 / 0,7 | 0,39 / 1,1 | 9,7° | 14,8° | 9 |
| 15° | 0,30 / 0,8 | 0,40 / 1,0 | 12,1° | 18,5° | 12 |
| 18° | 0,30 / 0,7 | 0,36 / 1,3 | 14,6° | 22,1° | 12 |
| 22° | 0,38 / 1,1 | 0,41 / 1,0 | 18,0° | 26,7° | 12 |

- Lecture : sur photo de bonne qualité, le redressement compense l'inclinaison jusqu'à ≈ 18° ; sur un entrée de gamme avec distorsion, l'erreur monte au-delà de 10°. L'estimation dépend du champ du téléphone (± 20 % entre 55 et 78°). L'alerte de biais actuelle (« 12° ») se déclenche en réalité entre 10 et 15° d'inclinaison du téléphone.
- **Choix : zone verte à 8° lus** (`GC_GUIDE.tilt`) : au pire (téléphone de 55°), 8° lus ≈ 10° vrais, encore sans perte ; plus strict que l'alerte de biais, qui reste inchangée et s'ajoute. Choix de Claude, **validé par l'utilisateur le 13 déc.** (point ouvert 4, partie zone verte).
- Limite connue, pour l'étape 6 : avec le zoom ×2 (conseil « Recule un peu et zoome ×2 »), le champ est environ deux fois plus étroit, et `gcTilt` lirait environ la moitié de l'inclinaison vraie. À traiter à l'étape 6 (champ lu sur la caméra si le navigateur le donne, sinon seuil adapté).
- Tests permanents (`--only zoneverte`) : estimation à ± 1° de 0 à 16° sur 6 faces (téléphone milieu de gamme) ; 5° → bien placée, 11° → « incline moins » ; alerte de biais toujours à 12° / × 1,15. Sabotages (zone verte laxiste, champ faux, zone verte ignorée) : attrapés. Un premier test lisait le champ dans le code et ne voyait donc pas un champ faux : corrigé (téléphone simulé à 66°, indépendant du code).

**13 déc. 2026 — Étape 3a, incertitude calculée (non publié)** — étape coupée en deux (3a : calcul et règle ; 3b : affichage « ± », textes, écrans).
- Prédicteurs relevés sur 108 photos du banc (le banc de précision, plus flou de 1,5 et 2,2 px, et inclinaison de 12 / 16 / 20° sur un entrée de gamme avec barillet) : l'erreur suit la dispersion des 41 lignes de chaque bord du cadre intérieur (écart interquartile, en px), la netteté (`cgQuality`) et l'inclinaison au-delà de 8°.
- Formule (`gcUncert`, constantes `GC_UF`) : **marge = 0,7 + 0,3 × dispersion + 3 × (0,3 − netteté si plus petite) + 0,05 × (inclinaison − 8°) si positive**, au moins 0,5 point, arrondie au dixième. C'est la plus petite (recherche sur une grille) qui contient l'erreur de **toutes** les photos. Marge moyenne : nettes 0,85 ; inclinaison 3-10° 0,90 ; barillet 0,97 ; milieu de gamme 0,98 ; entrée de gamme 1,27 ; vendeur 1,50 ; flou 2,2 px 1,42 ; inclinaison 20° 2,0.
- Règle : une face est « compatible » seulement si **toute** la fourchette passe le seuil strict (mesure + marge ≤ 55 pour PSA 10 au recto), « au-delà » si toute la fourchette dépasse la zone « à … » du texte officiel, sinon « en limite ». « Candidate » exige « compatible » PSA 10 et CGC Gem Mint 10 aux deux faces (le reste de la règle ne change pas).
- La marge est enregistrée avec la face (`u`, en dixièmes, entier de 1 à 50, sinon oubliée par `cleanGc`). Lignes placées à la main sur un recto sans bordure, et mesures enregistrées avant le 13 déc. : marge par défaut ± 1. **Conséquence** : une ancienne mesure « Candidate » entre 54,1 et 55 au recto (ou 74,1 et 75 au verso) passe en « À vérifier », car sa fourchette ± 1 touche le seuil. C'est voulu par la règle du § 2.
- Une ancienne version de l'app qui synchronise oublie `u` (elle ne connaît pas ce champ) : la mesure revient alors à ± 1, plus prudente. `MIN_VERSION` n'a pas besoin de changer.
- Limite : la formule est réglée sur le banc (photos fabriquées). Elle sera confrontée aux vraies notes à l'étape 9.
- Tests permanents : erreur vraie dans la fourchette sur les 84 photos du banc ; marge nette < entrée de gamme < vendeur, ≤ 1 sur photo nette ; 60 photos de 53/47 à 57/43 autour du seuil PSA 10 (haut et entrée de gamme), aucune « compatible » à tort ni quand la fourchette touche le seuil (48 « en limite ») ; cas limites de la règle (54,0 / 54,4 / 55,5 / 60,7 / 61,0 à ± 0,8) ; marge enregistrée qui change le résultat ; `u` piégé dans les données. Sabotages : fourchette ignorée, marge fixe, marge oubliée, pas de limite, sk laxiste : tous attrapés. « Fourchette ignorée » passait d'abord inaperçu (la mesure est assez juste pour ne jamais se tromper de côté sur le banc) : le test vérifie maintenant aussi la règle elle-même (jamais « compatible » quand la fourchette touche le seuil).

**13 déc. 2026 — Étape 3b, affichage de la fourchette (non publié)**
- Résultat : chaque face affiche « G/D 52,1/47,9 · H/B 50/50 ± 0,8 » (`gcPm` ; virgule en français, point en anglais ; « ± 0,8 » jamais coupé en fin de ligne). Même « ± » au bout des ratios en direct pendant l'ajustement des 4 lignes.
- Texte sous les notes (`gc_approx`), FR et EN : ce que veut dire « ± » (marge calculée pour chaque photo : netteté, régularité des bords, inclinaison) et la règle (« compatible » seulement si toute la fourchette passe le seuil, sinon « en limite »). Il remplace « Mesure approximative à ± 1 point ».
- Pas de fourchette dans le résumé de la fiche : il n'y affiche aucun ratio (seulement « au mieux PSA 10 », « en limite » le cas échéant), et un chiffre unique mélangerait recto et verso, qui n'ont pas le même seuil.
- Vérifié : résultat à 320 px (capture), `--only ecrans` (320 / 412 / 1366, clair / sombre, FR / EN, Mode Safe, données extrêmes), `parcours`, `camera`, textes, styles, contrôle rapide : 0. Sabotage « fourchette cachée » : attrapé.

**13 déc. 2026 — Étape 4, redressement à 24 px/mm : essai sur le banc (aucun code changé, décision de l'utilisateur attendue)**
- 66 photos (3 profils de téléphone × 6 faces × 3 inclinaisons, plus 12 avec barillet), mesurées à 12 et à 24 px/mm, d'abord avec la limite actuelle de 2000 px par photo (`cgPixels`, `max:2000`), puis en haute définition (photos 3000 × 4000, limite 4000).

| Essai | Erreur moy. / max | Refusées « floue » | Temps de mesure (ordinateur) |
|---|---|---|---|
| 2000 px, 12 px/mm (aujourd'hui) | 0,42 / 1,1 | 0 | 125 à 195 ms |
| 2000 px, 24 px/mm | 0,29 / 0,7 sur les seules photos acceptées | 46 sur 66 | 275 à 425 ms |
| 4000 px, 12 px/mm | **0,25 / 0,8** | 0 | 137 à 211 ms |
| 4000 px, 24 px/mm | 0,20 / 0,7 | 23 sur 66 | 300 à 425 ms |

- Avec la limite de 2000 px, la carte n'a que 10 à 17 px/mm sur la photo : 24 px/mm revient à agrandir l'image, le contrôle de netteté (réglé à 12 px/mm) la refuse, et la baisse d'erreur vient surtout des photos refusées. **24 px/mm n'apporte rien tant que la photo est réduite à 2000 px.**
- Le gros gain vient de **lire la photo en plus haute définition** (4000 px au lieu de 2000), même en gardant 12 px/mm : erreur moyenne 0,42 → 0,25, maximale 1,1 → 0,8, temps presque inchangé.
- 24 px/mm sur photo haute définition ajoute un petit gain (haut de gamme : 0,27 / 0,6 → 0,17 / 0,4), mais double le temps de calcul et la mémoire, et demande de régler à nouveau la netteté (sinon les photos d'entrée et de milieu de gamme sont refusées), le blanchiment et l'éditeur des 4 lignes.
- À vérifier avant de lire en 4000 px : mémoire et temps sur téléphone ralenti ×6, et définition réellement donnée par la caméra du navigateur (souvent 1920 × 1080 en direct ; les photos importées sont, elles, en pleine définition).

**13 déc. 2026 — Étape 4, décision et réalisation (non publié)**
- Décision de l'utilisateur, sur l'essai ci-dessus : photo de gradation lue jusqu'à **4000 px** (`GC_MAXPX`, caméra guidée et import ; le scan garde sa limite), redressement **gardé à 12 px/mm**, 24 px/mm écarté.
- Banc : nouveau groupe « haute définition » (6 photos 3000 × 4000) : erreur moyenne 0,18, maximale 0,5, marge moyenne ± 0,80 (photos nettes en 2000 px : 0,26 / 0,7). Les autres groupes ne bougent pas (leurs photos font 2000 px au plus).
- Téléphone ralenti ×6, photo de 3000 × 4000 : lecture + coins + mesure ≈ 2,5 s au lieu de ≈ 1,5 s à 2000 px ; mémoire de la page ≈ 74 Mo au lieu de ≈ 33 Mo. Sous la limite des images sur iPhone (16,7 millions de pixels ; 4032 × 3024 réduit à 4000 × 3000 = 12 millions).
- Tests permanents : groupe haute définition dans `PREC_REF` ; photo importée de 3000 × 4000 lue en pleine définition. Sabotage « photo réduite » (limite remise à 2000) : attrapé.
- À vérifier sur un vrai téléphone (étape de fin) : définition réellement donnée par la caméra du navigateur en direct (souvent 1920 × 1080, auquel cas le gain ne vient que des photos importées).

**13 déc. 2026 — Étape 5, bord extérieur mesuré : essayé, non gardé (aucun code changé, décision de l'utilisateur attendue)**
- Essai : sur les 41 lignes du cadre intérieur, recherche du passage bordure → fond jusqu'à 1,5 mm hors du contour des coins, sur la photo d'origine (au travers de l'homographie, pas sur l'image redressée qui s'arrête au contour), au dixième de pixel ; centrage = médiane des distances bord ↔ cadre ligne par ligne ; côté où moins de 25 lignes sont lisibles : bord des coins, comme avant.
- Banc (erreur moyenne / maximale, en points) :

| Variante | Nettes | Inclinaison | Distorsion | Milieu de gamme | Entrée de gamme | Haute définition | Tout |
|---|---|---|---|---|---|---|---|
| Bord tiré des coins (actuel) | 0,26 / 0,7 | 0,27 / 0,8 | 0,35 / 1,0 | 0,36 / 1,0 | 0,37 / 1,0 | 0,18 / 0,5 | 0,30 / 1,0 |
| Bord mesuré, passage à mi-contraste | 0,28 / 0,8 | 0,28 / 0,9 | **0,31 / 0,8** | 0,39 / 0,9 | 0,46 / 1,2 | 0,22 / 0,6 | 0,32 / 1,2 |
| Bord mesuré, même seuil que le cadre intérieur | 0,41 / 1,2 | 0,46 / 1,5 | 0,48 / 1,3 | 0,63 / 1,6 | 0,88 / 2,4 | 0,33 / 1,0 | 0,53 / 3,0 |

- Lecture : sur le banc, le contour des coins est déjà très juste (les coins sont affinés sur les bords, `cgRefine`) ; mesurer le bord n'aide que quand les bords se courbent (distorsion d'objectif) et ajoute du bruit ailleurs, surtout sur les photos floues ou très compressées. Avec la variante à mi-contraste, une photo sort même de sa fourchette. Règle du § 7 (« sans en faire monter une autre ») : **non gardé**.
- Piste pour l'étape 6 (distorsion) : n'utiliser le bord mesuré que lorsque la comparaison haut / milieu / bas montre des bords courbés. Limite du banc : ses cartes ont des bords parfaitement droits et nets ; sur de vraies cartes (coupe irrégulière, coins usés), le contour des coins peut être moins juste ; à revoir avec les vraies notes (étape 9).

**13 déc. 2026 — Étape 6, distorsion de l'objectif (non publié)**
- Indicateurs comparés sur le banc (114 photos, dont 18 au barillet de 3, 6 et 10 % avec la carte décalée dans la photo) :
  - écart de centrage entre tranches haut / milieu / bas (lecture littérale du brief) : 0,25 point en moyenne sur photo nette, 0,5 à 0,9 avec barillet ; ne dépasse presque jamais la marge : **mauvais détecteur** ;
  - **courbure des bords** (`gcCurve`) : position du cadre intérieur au milieu de chaque côté comparée au haut et au bas (même comparaison haut / milieu / bas, faite sur la forme des bords) : ≤ 0,8 px sans distorsion (vendeur : jusqu'à 1,4, ses photos ont un léger barillet), 1,1 px à 3 %, 1,8 px à 6 %, 3 px à 10 % : **retenu**, seuil 1 px (`GC_DIST.curve`).
- Problème corrigé : avec un barillet de 6 à 10 % et la carte décalée, l'erreur atteignait 1,7 à 2 points, hors de la fourchette (± 1,1 à 1,3).
- Quand les bords sont courbés (`gcDistort`) : fourchette élargie de 0,5 point par px de courbure au-delà de 1 px ; **bord extérieur mesuré** (code de l'essai de l'étape 5, `gcOuterSide`, dans ce cas seulement) ; conseil « Bords courbés par l'objectif : fourchette élargie. Pour une mesure plus sûre, recule un peu et zoome ×2. » aux lignes et au résultat (FR / EN).

| Groupe | Fourchette élargie seule | Élargie + bord mesuré (retenu) |
|---|---|---|
| Distorsion (banc, 2 et 4 %) | 0,49 / 1,0 | 0,42 / 0,8 |
| Barillet 6 % décalé | 0,77 / 1,7 (1 photo hors fourchette) | 0,50 / 1,3 |
| Barillet 10 % décalé | 1,33 / 2,0 | 0,85 / 1,3 |
| Nettes, inclinaison, téléphones, haute définition | inchangé (jamais signalées) | inchangé |

- Règle du § 7 : seul écart, le groupe vendeur passe de 0,47 à 0,48 en moyenne (une photo, qui a elle-même un barillet, est signalée), sans hausse du maximum ; dans la tolérance du banc. Objectif du § 8 « ≤ 1 point avec distorsion » : **atteint** (0,8).
- Références du banc mises à jour : distorsion 0,31 / 0,8 ; nouveau groupe « barillet fort » (6 et 10 %, carte décalée) 0,57 / 1,3 ; vendeur 0,48 / 1,0 ; tout 0,33 / 1,3 (hausse due au nouveau groupe, plus difficile).
- Limite connue, toujours ouverte : avec le zoom ×2 conseillé, le champ de la caméra rétrécit et `gcTilt` (étape 2) lit environ la moitié de l'inclinaison vraie ; la photo zoomée a en revanche moins de distorsion. À vérifier sur un vrai téléphone (le navigateur donne parfois le zoom de la caméra).
- Tests permanents : bords courbés signalés sur toutes les photos au barillet fort, sur aucune sans distorsion ; conseil affiché aux lignes et au résultat, absent sur une photo droite ; texte conditionnel affiché dans `ecrans`. Sabotages : courbure ignorée, bord non mesuré, conseil muet.

**13 déc. 2026 — Étape 7, deuxième photo à 180° (non publié)**
- Banc (18 photos par cas, la même carte tournée d'un demi-tour sous la même prise de vue ; erreur moyenne / maximale, en points) :

| Cas | Une photo | Moyenne des deux | Écart entre les deux | Marge : une photo → moyenne |
|---|---|---|---|---|
| Nette | 0,17 / 0,36 | 0,17 / 0,34 | 0,02 / 0,08 | ± 0,8 → ± 0,6 |
| Inclinée de 6° | 0,22 / 0,47 | 0,18 / 0,40 | 0,09 / 0,29 | ± 0,8 → ± 0,6 |
| Barillet 4 %, carte décalée | 0,36 / 0,68 | 0,23 / 0,47 | 0,38 / 0,60 | ± 1,2 → ± 0,9 |
| Entrée de gamme, 4° | 0,24 / 0,66 | 0,23 / 0,57 | 0,13 / 0,58 | ± 1,3 → ± 1,0 |
| Milieu de gamme, 7°, barillet 2 % | 0,29 / 0,71 | 0,24 / 0,49 | 0,21 / 0,52 | ± 1,0 → ± 0,8 |

- Lecture : la moyenne annule surtout les biais qui se retournent avec la carte (inclinaison, distorsion) ; sur une photo nette, elle n'apporte presque rien.
- Retenu (`gcCombine`) : parts gauche et haut de chaque photo, celles de la 2ᵉ retournées (100 − part : sa gauche est la droite de la carte), puis moyenne. Marge de la moyenne : 75 % de la marge moyenne des deux photos, jamais moins de la moitié de l'écart entre elles. Sur le banc, erreur ≤ 67 % de cette marge, aucune photo instable à tort (0 sur 90).
- « Mesure instable » quand les deux fourchettes ne se recouvrent pas (écart > somme des deux marges) : la 1ʳᵉ mesure est gardée, la 2ᵉ photo de nouveau proposée.
- Parcours : sous une face « en limite » (PSA 10), bouton « Affiner avec une 2ᵉ photo » ; consigne du demi-tour, même prise (coins, lignes) ; « Annuler » rend la 1ʳᵉ mesure et sa photo ; une fois faite, « Moyenne de 2 photos » à la place du bouton. Rien de nouveau n'est enregistré : seulement la mesure moyenne et sa marge.
- Tests permanents (partie `deuxieme`) : moyenne et ordre des côtés sur des mesures connues, proposée seulement en limite, annulation, moyenne enregistrée, mesure instable ; 5 sabotages.

**13 déc. 2026 — Étape 8, blanchiment au recto (non publié)**
- Banc (même méthode que le verso, 25 photos par bordure : 5 prises de vue, dont entrée de gamme, propre ou un coin blanchi) : bordure jaune, noire, argentée, rouge → coin blanchi trouvé 80 / 80, aucune fausse alerte (0 / 20) ; **bordure blanche (One Piece) : 0 / 20**, un liseré blanc ne se voit pas sur du blanc.
- Retenu : une bordure trop claire (luminosité > `GC_WLIGHT` = 205 ; l'argent, à 191, reste repéré) ou absente → « Recto : blanchiment non vérifiable sur la photo ; regarde les vues agrandies », jamais « RAS ». Le verso suit la même règle (verso sans bordure : « non vérifiable » au lieu de « RAS »).
- Résultat : une ligne par face (recto puis verso), zones entourées sur les vues agrandies du recto aussi. Blanchiment repéré au recto → « À vérifier », comme au verso.
- Données : `edges.f` (zones du recto) enregistré seulement s'il y en a ; sinon le format ne change pas (`edges: {b}`). Une ancienne version de l'app l'ignore sans erreur.
- Limite : banc aux bordures nettes et unies ; sur de vrais rectos (holo, bordure argentée brillante, reflets près des bords), fausses alertes possibles, à revoir avec les vraies notes (étape 9).
- Tests permanents : parties `blanchiment` (12 rectos), `recto` (parcours : repéré, non vérifiable, propre), `bareme`, `donnees`, `ecrans`, test d'intrusion ; 4 sabotages.

**14 déc. 2026 — Étape 9, comparaison avec les vraies notes (partie app faite, non publiée)**
- Premier jeu proposé : le même Mew ex 152/128 (illustration pleine) noté PSA 9, PCA 9,5 et CCC 10 (sous-note de centrage 9,5), en captures d'écran d'annonces. **Inutilisable** : carte à 400–600 px de large (moins de la moitié des 12 px/mm de l'app ; un point de centrage ≈ 0,06 mm, moins d'un demi-pixel), boîtier refusé comme prévu (« étui », « recule ») et ses reflets faussent les bords même avec les coins placés à la main, recto sans bordure (non mesurable), et seule CCC donne une sous-note de centrage (sans barème chiffré publié). Enseignement : la même carte reçoit 9, 9,5 et 10 selon la société.
- Jeu utile : cartes photographiées par l'utilisateur dans l'app (pleine résolution), à bordure, mesurées **avant l'envoi** puis notées avec sous-note de centrage (BGS, CGC, CCC ; TAG idéal). Mesure à travers un boîtier : petit chantier à part si besoin.
- Partie app : champ facultatif « Sous-note de centrage » (`grade.cs`, de 10 à 1 par demi-point) dans « Gradation & valeur manuelle » ; sur la fiche d'une carte gradée mesurée avant l'envoi, bloc « Centrage : mesure de l'app et note reçue » : prévision (note maximale du barème de la société, PSA / CGC / BGS ; « pas de barème chiffré » pour les autres), sous-note reçue, écart (« vu juste », « trop sévère », « trop indulgente »), écart moyen et tendance à partir de 3 cartes comparées (`GC_CMP_MIN`).
- Tests permanents : partie `notes` (nettoyage, formulaire, prévisions des trois barèmes dont « Gem Mint 10 », écart, écart moyen), `ecrans` (tous les textes) ; 4 sabotages. Un bug trouvé par ces tests : le barème CGC nomme sa note « Gem Mint 10 » (lue maintenant par `gcGn`).

**14 déc. 2026 — Étape 10a, photos de vendeur recadrées serré (non publié)**
- Cause des 6 refus à tort (étape 0) : coin de la carte à 6 px du bord de la photo (750 × 1000), sous le seuil `GC_EDGE` (2 %) ; la règle C1 « contour au bord : ce n'est pas la carte » répond « étui » ou « recule un peu ». Juste en main (on peut reculer), faux pour une photo d'annonce.
- Retenu, **en mode photo fournie seulement** (`gcFind(o, {photo:true})`, le mode en main et le scan ne changent pas) : un contour au bord aux proportions d'une carte (63/88 à ± `GC_PRAT` = 0,02 ; un étui rigide est à ≈ 0,04) est pris pour la carte, ses coins affinés sur les bords (`cgRefineEdges`).
- Pourquoi l'affinage : au ras de la photo, l'affinage habituel des coins abandonne ; les coins restent au pixel près, et à cette définition 1 px vaut près de 2 points de centrage (erreur jusqu'à 2,6 points, hors fourchette). Affinés, ils tombent à 0,1 px des vrais coins.
- Banc, groupe vendeur : 6 → 12 photos mesurées sur 12, erreur moyenne 0,48 → 0,42, maximale 1,0 → 1,1 (dans la tolérance), toutes dans leur fourchette. Références mises à jour (`PREC_REF` : vendeur 0,42 / 1,1 / 0 ; tout 0,33 / 1,3 / 0).
- Limite : une pochette souple (66 × 91 mm, proportions proches de la carte) qui remplit la photo serait prise pour la carte ; un étui rigide qui remplit la photo est refusé, ou c'est la carte elle-même qui est trouvée et mesurée juste (banc : jamais un chiffre faux).
- Tests permanents (partie `etuis`) : 3 cartes recadrées au ras, refusées en main, mesurées dans leur fourchette en photo fournie ; 3 étuis qui remplissent la photo, refusés ou mesurés juste ; 3 sabotages.

**14 déc. 2026 — Étape 10b, section Wishlist « photos du vendeur » (non publié)**
- Fiche d'une carte de la Wishlist : bouton « Vérifier avec les photos du vendeur » (`gcWishBlock`), puis le résumé marqué « Indicatif » et « Refaire la vérification ».
- Parcours (`GC.mode = 'photo'`) : import seulement (pas d'appareil photo), liste « À demander au vendeur » (recto et verso en pleine définition, à plat et de face, fond uni sans flash ni reflet, carte entière hors de son étui) avec « Copier la liste » ; même analyse, avec l'option photo de l'étape 10a ; pas de 2ᵉ photo à 180° (la photo est celle du vendeur) ; bords courbés → « demande au vendeur une photo prise de plus loin, zoomée » au lieu de « recule et zoome ».
- Résultat : bandeau « Indicatif · mesuré sur les photos du vendeur, à confirmer carte en main » ; enregistré avec `p: true`, jamais « Candidate » (`gcStatus`) ; pas de pastille dans la Wishlist. Carte achetée ensuite : la mesure indicative reste, « À vérifier » jusqu'à une vérification en main.
- Tests permanents (partie `fournie`) : bouton dans la fiche, import seulement, liste et copie, photo recadrée au ras acceptée, verso, bandeau, pas de 2ᵉ photo, « À vérifier » même quand la mesure serait « Candidate », enregistrement, données `p`, carte achetée, mode en main inchangé ; `ecrans` : tous les nouveaux textes ; 6 sabotages.

**14 déc. 2026 — Étape 11, CCC en mesure seule (non publié)**
- Résultat de « Vérifier pour la gradation » : sous les notes PSA, CGC et BGS, une ligne « CCC · Centrage mesuré seulement : CCC ne publie pas de seuil chiffré (note de centrage de 8 à 10, sans ratio) » (`GC_MEASURE_ONLY`, `gcMeasureOnly`). Le centrage mesuré est celui des faces, affiché au-dessus. Aucune note CCC estimée, et CCC n'entre pas dans le statut : jamais de pastille « Candidate » à cause de CCC.
- Carte gradée CCC (étape 9) : sous-note de centrage affichée, « CCC ne publie pas de barème de centrage chiffré : pas de prévision », hors de l'écart moyen.
- Libellés CCC : **pas intégrés**. Ceux du brief (Black Label 10, Gold Label 10, Gem Mint 9,5 et 10, Mint 9, Off-centered sous 8) ne couvrent pas 8,5 à 1, et le site CCC n'est pas joignable d'ici ; à relever par l'utilisateur sur la page officielle (comme pour BGS le 1er déc.).
- Tests permanents : partie `recto` (ligne CCC présente, sans note, même quand la mesure permet « Candidate » ; CCC absent des notes estimées), `ecrans` (texte affiché) ; 1 sabotage.
