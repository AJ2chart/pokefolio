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

À traiter comme des cas à part, avec un test permanent chacun ; liste à compléter à chaque nouveau cas rencontré.

| Cas | Ce qui sort de la règle | Attendu |
|---|---|---|
| Mew R/G/B de la 30ᵉ (`30th-R`, `30th-G`, `30th-B`) | pas de numéro chiffré, même dessin en trois couleurs, pas de bordure imprimée | la bonne couleur, sinon demander de choisir ; pas de centrage recto inventé, verso mesuré |
| Réimpressions (Collection Classique de la 30ᵉ, Célébrations) | même illustration que l'original, numéro d'origine imprimé | montrer les cartes possibles et demander de choisir |
| Holo à fort reflet (Sulfura 130, Dracaufeu OBF) | l'empreinte ne la fait pas remonter | lecture du numéro en secours, sinon « non reconnue » |

Règle commune : dans le doute, demander ; jamais annoncer une autre carte. Le scan à la caméra a les mêmes cas : reprendre cette liste s'il reçoit un jour cette reconnaissance.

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

### Mew R/RGB (`30th-R`), essai du labo du 25 déc. (v-198)
- Recto en pochette noire, lumière orange, surface métallique : « non reconnue » (6,8 s, 14 vérifiées), puis « Chercher à la main » → « image officielle illisible ».
- **Défaut sûr, trouvé grâce à l'utilisateur (« la carte officielle n'est pas trouvée via la recherche »)** : dans la recherche à la main du labo, `lfSearch` appelle `lfCard(c)` sans identifiant Scrydex, et `lfScrydex` renvoie `null` pour toute la 30ᵉ. Les cartes de la 30ᵉ sans image TCGdex (Mew R/G/B, Collection Classique) n'y ont donc aucune image. Correction : utiliser la table `u` de `labo/empreintes.json` (`30th-R` → `me55-R`), comme `lqCard`.
- **Pas encore su : pourquoi la reconnaissance automatique échoue.** Elle passe bien par `me55-R`. Rejouée hors navigateur sur la photo réduite, `30th-G` est 1re (22) et `30th-R` 2e (28) : elles font partie des 6 premières vérifiées. Soit l'image ne s'est pas chargée, soit la comparaison a refusé la carte. L'export ne le dit pas : y ajouter les candidates vérifiées (points, ressemblance) et le nombre d'images non chargées (`ko`).
- **À prévoir en 15b** : les trois Mew ont le même dessin en rouge, vert et bleu, et tout est comparé en noir et blanc (empreintes R et G à 12 bits l'une de l'autre). Il faut départager par la couleur ou la lettre, sinon demander de choisir comme pour les réimpressions.
- Centrage placé à la main par l'utilisateur : G/D 51,9/48,1, H/B 53/47.
- **Dans l'app (essai de l'utilisateur, 25 déc.)** : la carte existe, son bord est trouvé, pas le cadre intérieur. Pas de bordure imprimée ; seulement deux traits fins, un vert et un blanc décalé en haut à gauche du vert. Lus à l'œil sur sa photo : le vert donne G/D 56/44 et H/B 42/58, le blanc 44/56 et 36/64. **Aucun centrage fiable au recto sans savoir comment ces traits sont placés sur l'image officielle.** À prévoir : dire clairement « pas de cadre fiable sur cette carte » et mesurer le verso seul, plutôt que demander de placer les lignes.
- **Comparé à trois exemplaires gradés** (captures envoyées par l'utilisateur, lues à l'œil, trait vert, ± 2 à 3 points ; bords brouillés par les boîtiers) :

| Exemplaire R/RGB | G/D | H/B |
|---|---|---|
| Celui de l'utilisateur | 56/44 | 42/58 |
| PSA 9 (FR) | 58/42 | 40/60 |
| CCC 10, sous-note centrage 9 (FR) | 60/40 | 45/55 |
| AOG 10 (EN) | 63/37 | 45/55 |

  Les quatre ont plus de marge à gauche et en bas : le dessin n'est sans doute pas centré. Les seuils habituels appliqués à ce trait seraient donc faux. Piste : pour une carte sans bordure, mesurer le décalage par rapport à la position normale du dessin (image officielle ou moyenne d'exemplaires), pas un rapport G/D.
- **Photo : ne pas la demander ni la mettre dans le dépôt public** (carte de grande valeur).
