# Gleamvault — brief « Import groupé : reconnaître plusieurs cartes d'un coup » (lot 15)

Écrit le 24 déc. 2026, après l'essai du labo par l'utilisateur sur son téléphone : 20 photos importées ensemble, 20 cartes reconnues. « L'ajout global comme ça c'est incroyable. »

## Objectif

Choisir plusieurs photos de la galerie, laisser l'app reconnaître les cartes, vérifier la liste, puis tout ajouter à la Collection en un appui. D'abord un bouton « Tout reconnaître » dans le labo, utile tout de suite pour les essais du lot 14.

## Ce qui existe

- `labo/reconnaitre.js` : reconnaissance sans rien taper (`lqFind`), une photo à la fois ; bouton par ligne (`lqRun`). Tables : `hashes/pk-fr.json` et `labo/empreintes.json` (cartes FR sans image TCGdex, promos MEP comprises).
- `labo/labo.js` : import de plusieurs photos (`lbAdd`), lignes traitées l'une après l'autre.
- `js/trouver.js` : preuve par l'illustration (`lfFind`), OpenCV à la demande (`lfLoad`).
- `js/scan.js` : `entryFromDetail` (crée l'exemplaire) et `quickAdd` (ajoute ou augmente la quantité, avec « Annuler »). **Même règle de regroupement pour l'import groupé : la mettre en commun, ne pas la recopier.**

| Mesures de départ | Reconnues | Fausse carte annoncée | Temps par photo |
|---|---|---|---|
| Banc, 36 photos | 33 | 0 | ≈ 1,2 s (serveur) |
| Téléphone de l'utilisateur, 20 photos en étui (celles du banc, en 3000 × 4000) | 20 | 0 | 1,7 s en médiane, 3,9 s au pire |

## Limites à respecter dans l'écran

- **La langue n'est pas reconnue** : l'illustration est la même en FR, EN et JA. Elle est choisie pour tout le lot, modifiable carte par carte.
- **La version n'est pas reconnue** (normale, reverse, holo) : version par défaut de `entryFromDetail`, modifiable avant l'ajout.
- **Réimpressions à la même illustration** : montrer les autres cartes possibles (`aussi`) et demander de choisir avec le numéro.
- Une carte par photo. Pokémon seulement (One Piece : images illisibles par le navigateur ; Magic : pas au banc).
- Une carte japonaise à illustration propre n'est pas dans les tables : « non reconnue ».

## Cartes particulières (demande de l'utilisateur, 25 déc. 2026)

À traiter comme des cas à part, avec un test permanent chacun ; liste à compléter à chaque nouveau cas. Recherche faite le 25 déc. dans les empreintes du dépôt (19 322 cartes) ; les nombres sont ceux de ce jour-là.

| Cas | Cartes concernées | Attendu |
|---|---|---|
| **Pas d'image dans « Chercher à la main » du labo** | 33, toutes de la 30ᵉ : Mew R, G, B et les 30 de la Collection Classique. Pour les 2 019 autres cartes sans image française, l'adresse est la même que dans l'app. | corrigé en 15a-2 |
| **Pas de numéro chiffré** | 7 : Mew R/RGB, G/RGB, B/RGB ; HeartGold SoulSilver `hgss1-ONE`, `hgss2-TWO`, `hgss3-THREE`, `hgss4-FOUR` | la lecture du numéro ne peut pas aider : reconnaître la lettre ou le mot, sinon demander |
| **Même dessin, autre couleur** | Mew R et G (12 bits d'écart sur 128 ; B est plus loin) ; énergies de base `sve` et `mee` | départager par la couleur (tout est comparé en noir et blanc aujourd'hui), sinon demander |
| **Cartes presque identiques** (12 bits d'écart au plus) | 1 087 cartes en 498 groupes : surtout des réimpressions d'une extension à l'autre (`me02.5` avec `sv10`, `sv01` avec `sv04.5`, `sv06` avec `sv08.5`, Collection Classique avec les originaux) et des énergies | montrer les cartes possibles et demander de choisir avec le numéro |
| **Holo et non holo, deux numéros dans la même extension** | anciennes séries, par exemple `neo2-2` et `neo2-21`, `base3-13` et `base3-28`, `ecard1-4` et `ecard1-37` (ressemblances repérées par les empreintes, à confirmer) | lire le numéro, sinon demander : le prix peut être très différent |
| **Pas de bordure imprimée** | Mew R/G/B, et sans doute une partie des full art ; non comptées (images officielles nécessaires). Les Futuristic rare 157 et 158 de la 30ᵉ sont à vérifier. | pas de centrage recto inventé, verso mesuré |
| **Empreinte anglaise seulement** | 1 163 cartes (`ecard3`, `bw11`, `gym1`, `gym2`, `base4`, `lc`, `ex7`, `pl4`…), absentes de la table utilisée | « non reconnue » aujourd'hui ; ajouter `pk-en` si l'utilisateur importe des cartes anglaises |
| **Holo à fort reflet** | Sulfura 130, Dracaufeu OBF | lecture du numéro en secours, sinon « non reconnue » |

- Une empreinte proche ne prouve pas une confusion : c'est la liste des cartes à essayer en priorité.
- **À faire en 15b, liste des cartes sans bordure** : passer chaque image officielle dans `leRef` (tâche de nuit) ; un cadre `F` absent veut dire « pas de bordure ».
- Règle commune : dans le doute, demander ; jamais annoncer une autre carte. Le scan à la caméra a les mêmes cas : reprendre cette liste s'il reçoit un jour cette reconnaissance.

## Étapes (une session chacune)

**15a. « Tout reconnaître » dans le labo.** L'app ne change pas. Peut se faire avant la fin du lot 14.
- Un bouton en haut : traite l'une après l'autre les photos pas encore reconnues, avec « 7 / 20 » et « Arrêter ».
- Une photo en erreur n'arrête pas les autres ; un second appui reprend celles qui manquent.
- Bilan en haut : reconnues, non reconnues, temps médian.
- Afficher la marge ± du nouveau moteur (`lfEdges` la donne déjà dans `u`) à côté de « Vrai bord », et l'ajouter à l'export : elle manque pour juger les essais du lot 14.
- Fin : 20 photos traitées en un appui, arrêt et reprise testés, mêmes résultats que le bouton de chaque ligne.

**15b. La reconnaissance dans l'app, rien de visible.** Pas avant que l'utilisateur ait validé le lot 14.
- **Accord à demander d'abord** : OpenCV (≈ 4 Mo, une seule fois) a été accepté le 23 déc. « pour la gradation seulement ». Ici il servirait aussi à l'import groupé, avec ≈ 0,5 Mo d'empreintes.
- Partie calcul de `labo/reconnaitre.js` déplacée dans `js/`, partie écran laissée dans `labo/` : un seul moteur, aucune copie (comme en 14a).
- `labo/empreintes.json` déplacé avec les autres tables et refait par la tâche de nuit : sinon les nouvelles promos ne seraient jamais reconnues.
- **Secours à essayer : lire le numéro** quand aucune candidate n'est prouvée (voir RETEX, essai du 25 déc.), puis vérifier la carte par l'illustration comme les autres. À garder seulement s'il ajoute des cartes au banc sans mauvaise carte annoncée ; à couper en une session à part si c'est trop long.
- Fin : `tests/trouver_mesure.py --only reco` donne les mêmes chiffres ; l'ouverture de l'app ne télécharge rien de plus.

**15c. L'écran d'import.** Maquette du 24 déc. (4 écrans) : https://claude.ai/artifact/Y8bSsS9WNjcpC4z7GgaQAa
- Montrée à l'utilisateur, qui n'a pas demandé de changement. **Deux choix de Claude à lui faire confirmer avant de coder** : la même carte vue sur 2 photos part d'une quantité 2 (avec « Vue sur 2 photos »), et non 1 ; les cartes « À régler » ne bloquent pas l'ajout des cartes sûres.
- Entrée dans Ajouter, Pokémon : « Importer plusieurs photos ». Téléchargement annoncé avant le premier usage.
- Pendant : avancement, « Arrêter » (les cartes déjà reconnues restent dans la liste).
- Liste à vérifier : photo et image officielle côte à côte, nom, numéro, extension, langue, version, quantité − / +, « déjà dans ta Collection × 2 », case pour retirer la ligne.
- La même carte sur plusieurs photos : une seule ligne, quantité additionnée, avec toutes ses photos visibles (ce peut être deux fois la même photo, ou un recto repris).
- Non reconnue : « Chercher à la main » ou « Ignorer ». Un verso est ignoré et le dit.
- **Rien n'est ajouté avant « Ajouter les N cartes ».** Ensuite, un seul « Annuler » défait tout le lot.
- Mémoire : une seule photo décodée à la fois ; ne garder que des vignettes. 50 photos au plus par lot (à ajuster après mesure), avec un message clair au-delà.
- Hors ligne ou réseau coupé en route : le dire, garder ce qui est déjà reconnu, proposer « Réessayer ».

**15d. Essai et publication.**
- Essai de l'utilisateur sur son téléphone avec au moins 20 cartes **jamais photographiées**, en étui et hors étui.
- Contrôle complet à 0 point, puis accord avant `git push` sur `main`.

## Contraintes

- Aucune photo gardée ni envoyée.
- Aucune donnée existante ne change de forme : import, synchro, export et `MIN_VERSION` inchangés.
- Le scan d'une carte et l'ajout rapide ne changent pas de comportement.
- Textes FR et EN, 320 / 412 / 1366 px, Mode Safe (aucun montant).

## Critères de fin

| Mesure | Seuil |
|---|---|
| Cartes reconnues sur le banc | ≥ 33 sur 36 |
| Mauvaise carte annoncée | 0 |
| Temps par photo sur le téléphone | ≤ 3 s en médiane, hors premier téléchargement |
| 50 photos de 3000 × 4000 à la suite | sans plantage |
| « Annuler » | Collection identique à celle d'avant |

Un test permanent par règle de la liste (regroupement, déjà possédée, réimpression, verso, arrêt, réseau coupé, annulation).

## Hors du lot

Le scan à la caméra garde son moteur. Y brancher cette reconnaissance (cartes en étui, full art) serait un lot à part, à décider après la 15b.

## RETEX

### 15a — « Tout reconnaître » dans le labo (24 déc. 2026)
- **Fait** : un bouton en haut du labo appelle le bouton de chaque ligne (`lqRun`), une photo après l'autre (`lqAllRun`, `labo/reconnaitre.js`) ; aucune recherche recopiée. « 7 / 20 », « Arrêter » (la photo en cours se termine), bilan « Cartes reconnues ».
- **Reprise** : un nouvel appui refait les photos jamais essayées ou en erreur (réseau), et celles « non reconnues » dont des images officielles manquaient. Une vraie « non reconnue » ou un fichier illisible n'est pas refait : la réponse serait la même.
- **Marge ±** de `lfEdges` affichée à côté de « Vrai bord » et exportée (`trouver.bord.u`) ; bilan exporté aussi (`rOk`, `rKo`, `rErr`, `rMain`, `rMs`).
- **Mesuré** sur les 20 photos d'étuis, vrai moteur, arrêt après la 3e puis reprise : 20 / 20, mêmes cartes, coins, centrages et marges que ligne par ligne ; 2,1 s de recherche par photo en médiane (serveur, deux navigateurs à la fois).
- **Pour la 15c** : le bouton est modifié sur place, jamais redessiné, sinon un appui sur « Arrêter » au changement de photo se perd. Le verso est « reconnu » comme « Dos Pokémon » : c'est ainsi que l'écran d'import pourra l'ignorer.
- Tests : `labo_t.py --only tout` (simulé, 8 sabotages), `trouver_mesure.py --only tout` (vrai moteur).

### Essai de l'utilisateur sur son téléphone (25 déc. 2026)
- « Tout reconnaître » sur 16 photos, 10 cartes jamais au banc : 15 reconnues, 0 mauvaise carte signalée ; 2,2 s en médiane, 8,5 s pour la photo ratée. Les deux ressemblances les plus faibles (Collection Classique 005 : 0,61 ; 018 : 0,63) sont confirmées justes par l'utilisateur.
- **Ratée : Sulfura 130/128 (`30th-130`)**, en toploader avec pochette noire, reflet holo, lumière orange. Elle est dans `hashes/pk-fr.json`, mais jamais vérifiée. Rejoué hors navigateur sur la photo (réduite à 1659 × 2212) : contour posé sur le toploader → 18e candidate (6 vérifiées) ; bords placés à l'œil → 75e ; recherche partout → 142e. Vérifier un peu plus de candidates ne suffit donc pas.
- **Numéro lisible** : carte redressée avec les bords placés à l'œil, zone du numéro seule, Tesseract lit « 130/128 » avec certains réglages (bloc de texte, gris ou inversé), rien avec d'autres. Pas essayé avec un contour faux : il faudra d'abord trouver le bord. Même piste que pour le Dracaufeu OBF (« 215/197 », lot 10c).
- Non vérifié : si Sulfura serait acceptée par l'illustration une fois candidate (images officielles non accessibles pendant l'essai).
- **Photo temporaire (demande de l'utilisateur, 25 déc.)** : `sulfura-130-toploader.jpg`, seule sur la branche `photos-15b-sulfura`. La lire dans un dossier temporaire (`git fetch origin photos-15b-sulfura`, puis `git show FETCH_HEAD:sulfura-130-toploader.jpg > /tmp/sulfura.jpg`). **Ne jamais la fusionner ni la copier dans `main`** ou une autre branche. **Une fois la 15b finie, ou la piste du numéro abandonnée, supprimer la branche** (`git push origin --delete photos-15b-sulfura`) et le dire à l'utilisateur.

### Mew R/RGB (`30th-R`), diagnostic du 25 déc. (v-198)
- **Défaut sûr** : dans « Chercher à la main » du labo, « image officielle illisible ». `lfSearch` appelle `lfCard(c)` sans identifiant Scrydex, et `lfScrydex` renvoie `null` pour toute la 30ᵉ. Correction : utiliser la table `u` de `labo/empreintes.json` (`30th-R` → `me55-R`), comme `lqCard`.
- **Pas encore su : pourquoi « Reconnaître la carte » échoue aussi.** Elle passe bien par `me55-R`. Rejouée hors navigateur, `30th-G` est 1re (22) et `30th-R` 2e (28), donc parmi les 6 premières vérifiées. Soit l'image ne s'est pas chargée, soit la comparaison a refusé la carte (surface métallique ?). L'export ne le dit pas : y ajouter les candidates vérifiées (points, ressemblance) et le nombre d'images non chargées (`ko`).
- **Centrage** : pas de bordure imprimée, seulement deux traits fins, un vert et un blanc décalé en haut à gauche du vert. Trois exemplaires gradés vus en ligne, lus à l'œil sur le trait vert (± 2 à 3 points, bords brouillés par les boîtiers) :

| Exemplaire R/RGB | G/D | H/B |
|---|---|---|
| PSA 9 (FR) | 58/42 | 40/60 |
| CCC 10, sous-note centrage 9 (FR) | 60/40 | 45/55 |
| AOG 10 (EN) | 63/37 | 45/55 |

  Tous ont plus de marge à gauche et en bas : le dessin n'est sans doute pas centré, et les seuils habituels appliqués à ce trait seraient faux. Piste : pour une carte sans bordure, mesurer le décalage par rapport à la position normale du dessin (image officielle ou moyenne d'exemplaires), pas un rapport G/D.

### Carte couchée sur la photo, diagnostic du 25 déc. (v-199)
- Essai de l'utilisateur : recto et verso d'une carte posée à plat sur un tapis à motifs, photos en 4000 × 3000, carte couchée (haut de la carte à droite). Les deux « non reconnue » (11,5 et 7,6 s). Cas courant : téléphone tenu à plat au-dessus d'une table, l'orientation enregistrée peut être fausse.
- **Cause** : `lqAll` ne cherche que des cartes droites, et `lqNear` suit l'ordre des coins du contour. Le contour automatique est faux aussi (cadre de l'illustration pris pour la carte, ou carte introuvable), à cause du tapis ; ce n'est pas lui qui bloque.
- **Preuve** : `lqAll` rejouée hors navigateur sur les captures du labo (basse définition), sans autre changement que la rotation.

| Photo | Couchée, comme envoyée | Redressée de 90° | Tournée de 180° ou 270° |
|---|---|---|---|
| Pikachu 58/102 | `base1-58` absente des 120 premières | 1re (20) | absente |
| Dos | absent des 120 premières | 1er (12) | absent |

- **Le moteur de centrage n'est pas touché** : `lfFind` et `lfEdges` donnent les mêmes chiffres sur un dos tourné de 0, 90, 180 et 270° (moins de 0,5 point d'écart). Depuis la fiche d'une carte, une photo couchée doit donc passer.
- **À faire (15a-3)** : si rien n'est prouvé, essayer la photo tournée de 90° et 270° ; photo en largeur : commencer par ces deux sens (la recherche y est aussi 3 fois plus rapide sur serveur, 11 s contre 40 s sur la capture). 180° en dernier. Pour `lqNear`, essayer les 4 ordres de coins. Ne pas allonger le cas courant : une carte droite reconnue s'arrête comme aujourd'hui.
- **Piège** : ce Pikachu est celui de la Collection Classique (`30th-c-014`, tampon 30), mais c'est l'original `base1-58` qui sort premier. Il faut proposer les deux, jamais annoncer l'original seul.
- **Critère de fin** : les 36 photos du banc tournées de 90, 180 et 270° donnent le même nombre de cartes reconnues qu'à l'endroit, 0 mauvaise carte ; temps des photos droites inchangé à 10 % près ; un test permanent.
