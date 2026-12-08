# Gleamvault — consignes pour Claude

Gleamvault (ex-Pokéfolio) : app web installable (PWA) pour suivre sa collection de cartes à collectionner (Pokémon, Magic, One Piece) — recherche, prix, scan, wishlist, comptes synchronisés. En ligne sur https://aj2chart.github.io/pokefolio/ (GitHub Pages, branche `main`).

Décisions : `docs/decisions.md` (à lire avant un chantier). Notes détaillées et schéma des connexions : documents du Projet claude.ai « Gleamvault » et page de notes https://claude.ai/artifact/GTX48nTMYfvcTdkUkd9y5a — inaccessibles depuis Claude Code : ce qui compte pour développer doit être dans ce fichier ou dans `docs/`.
- Briefs de chantier : `docs/briefs/` (un fichier par chantier, à lire en entier avant de commencer ; noter les retours d'expérience dans sa section RETEX).
- **Les notes du Projet font foi.** Ce fichier contient l'essentiel pour travailler ; les notes complètes ne sont relues que pour un chantier d'architecture.
- README et page de notes : mis à jour **seulement au Contrôle béton** (pas à chaque retouche ni à chaque version).

<!-- DÉBUT bloc commun « Façon de travailler » — identique dans Gleamvault, Carnet d'aube et Trad Journal : le modifier partout à la fois -->
## Façon de travailler (demandée par l'utilisateur, valable sur tous ses projets)
- Répondre en français, simplement : l'utilisateur n'est pas développeur. Interface, commentaires et messages de commit en français.
- **Au début de chaque réponse, donner le temps estimé** pour traiter la demande (mise à jour, build, Contrôle béton…).
- **Ne jamais lancer une commande sans l'avoir expliquée avant en mots simples** (ce qu'elle fait, sur quoi, si elle modifie quelque chose). Pas de commandes « au pif ».
- **Ne jamais publier sans l'accord explicite de l'utilisateur** : pas de `git push` sur la branche principale, de PR fusionnée ni de nouvelle version sans son « oui ».
- D'autres sessions Claude modifient aussi le dépôt : toujours `git pull` avant de travailler.
- Les tests vont dans le dépôt (dossier `tests/`), jamais seulement dans un dossier temporaire.
- **Décisions** : lire `docs/decisions.md` avant un chantier ; y ajouter une ligne datée pour chaque choix tranché par l'utilisateur (le quoi et le pourquoi, en une phrase).
- **Contrôle béton** (skill `controle-beton` du compte) après une grosse évolution : zéro alerte tolérée, tout bug laisse un test permanent, rapport jamais tronqué. Relever spontanément toute nouvelle règle utile au Contrôle béton.
- Mobile : un champ de saisie ne doit jamais être recouvert par le clavier ; l'anticiper dès la conception et le vérifier avant de livrer.
- Vérifier et optimiser le code de temps en temps si sa taille ou sa complexité ralentit le travail.
<!-- FIN bloc commun -->

## Propre à Gleamvault
- `git push` sur `main` met l'app en ligne pour tout le monde.

## Le code
- `index.html` : la page seule (ni script ni bloc `<style>` : la politique de sécurité CSP interdit tout script en ligne ; jamais d'attribut `on…=`, utiliser `data-err` / `data-act` ou `addEventListener`).
- `styles.css` : tous les styles, chargés dans le `<head>` avant `boot.js` (la page n'est jamais affichée sans style).
- `i18n.js` : tous les textes FR/EN (objet `I18N`), chargé avant `js/`.
- `icons.js` : les dessins SVG (drapeaux, onglets, icônes des Réglages, mot de passe, roue des bonnes affaires, logo de partage), chargé avant `js/`.
- `js/*.js` : l'application, en 13 fichiers (voir « Carte du code »), ex-`app.js` découpé le 1er déc. 2026 sans rien réécrire (+ `js/gradation.js` le même jour, `js/cardgeom.js` le 2 déc.). `boot.js` : démarrage (police, écran de lancement). `sw.js` : service worker (cache `gleamvault-vNN`, à incrémenter si `sw.js`, les icônes, le manifeste ou la liste des fichiers changent ; il garde les fichiers versionnés `?v=` de la page, `.js` et `.css`).
- Règles d'écriture : un texte = une clé par ligne dans `i18n.js`, en FR et en EN, dans le même ordre (`tests/i18n_t.py`) ; une règle CSS par ligne au minimum ; pas de nouvelle ligne de plus de ~200 caractères (couper un gabarit après un `${`, jamais au milieu du HTML, sinon le rendu change). Restent plus longues : des textes de `i18n.js`, quelques règles de `styles.css`, deux tracés de `icons.js`, et ≈ 250 lignes anciennes de `js/` (toutes sous 500).
- `supabase/*.sql` : tables et règles d'accès (lancées à la main par l'utilisateur dans Supabase). `supabase/functions/notify-prices/` : éditer `src/`, puis `node tools/build-push.mjs` génère `index.ts` (à coller dans Supabase par l'utilisateur).
- Noms internes à ne pas changer (données des utilisateurs) : clés `pf_*`, base IndexedDB `pokefolio`, table `user_data`.
- Supabase : seule la clé publique est dans le code ; ne jamais y mettre de clé secrète.
- Vérification de syntaxe : `node --check` sur chaque `js/*.js`, `boot.js`, `i18n.js`, `icons.js`, `sw.js`.

## Carte du code (`js/`, chargés dans cet ordre par `index.html`, après `i18n.js` et `icons.js`)
Scripts classiques (pas de module ni d'outil de build) : les fonctions et variables globales sont partagées entre fichiers comme avant. Chaque fichier commence par `'use strict';`.
| Fonctionnalité | Fichier |
|---|---|
| Sécurité (anti-cadre), journal d'erreurs, constantes, jeux, réglages et stockage (`LS`, `pf_*`), collection dans IndexedDB, index des cartes Pokémon (`loadIndex`), file d'appels Scryfall | `js/etat.js` |
| Prix (`refreshPrices`, `pickPrice`, `entryValue`), état des cartes et alertes de prix, instantanés de valeur | `js/prix.js` |
| Outils d'affichage : fenêtres (`openModal`), messages (`toast`), retour arrière, images | `js/interface.js` |
| Comptes et synchro Supabase (`initSupabase`, `syncNow`), notifications de prix appli fermée (Web Push) | `js/compte.js` |
| Navigation (`route`, `render`, onglets), vue Collection, partage public de la wishlist | `js/collection.js` |
| Ajouter / recherche Pokémon et Magic | `js/recherche.js` |
| One Piece, **et la vue Ajouter elle-même (`viewAdd`)**, tirer pour actualiser | `js/onepiece.js` |
| Géométrie de la carte, partagée par le scan et la gradation : détection des coins (`cgDetect` : droites, étui transparent, carte coupée, côté qui sépare deux zones `cgSep` ; `cgFindCard` : fond uni), affinage (`cgRefineEdges`, bord de la carte dans une pochette noire `cgSleeve`), rebord clair d'un étui (`cgRim`), homographie et redressement (`cgWarp`), qualité (`cgQuality`), coins à la main (`cgCornerEditor` ; option `big` de la gradation : image ≈ 72 % de l'écran, bouton de coin = zoom ×4 sur ce coin) ; sans bibliothèque | `js/cardgeom.js` |
| Scan en mode document : caméra en direct (`scanLive`, contour sur un aperçu de `SCAN_PREVIEW` px, conseils, photo automatique `settings.autoScan` ; option `host` : affichée dans une fenêtre déjà ouverte, utilisée par la gradation), journal du scan (`scanReason`, `scanSessEnd` : codes de raison et résumé, source `scan` du journal d'erreurs), reflet sur une zone lue (`scanGlareZone`), déroulé commun aux 3 jeux (`scanStart` → coins → `scanGo` : redressement, qualité, lecture des zones `SCAN_ZONES`, nouvel essai retourné), Tesseract, reconnaissance par l'image (`recognize`, `PHASH_URL`), icônes `XICON` / `BELL` | `js/scan.js` |
| « Vérifier pour la gradation » : barèmes officiels datés (`GRADE_CENTER`), par face : temps 1 = coins proposés (`gcFind` : étui → « Mesure incertaine », contour au bord de la photo → « Recule un peu » ou étui (`gcInner`), rien trouvé → rectangle par défaut) puis l'outil des coins du scan (`cgCornerEditor`, tel quel), alerte de biais (`gcSkew`, face marquée `sk`) ; temps 2 = redressement et contrôle (`gcMeasure` : flou, reflets), 4 lignes du cadre intérieur à ajuster, ratios en direct colorés ; résultat, blanchiment, pastille (`gcBadge`, `gcSt`), statut (`gcStatus`) ; bouton en haut de la fiche (`gcTopBlock`), proposition après un scan (`gcAskAfterScan`, réglage `settings.gcAsk`, `scanPickAt` dans `scan.js`), filtre de la Collection (`gcFilterRow`, dans `collection.js`) ; champ `gc` de l'exemplaire (validé par `cleanGc` dans `etat.js`) ; aucune photo gardée | `js/gradation.js` |
| Fiche carte (`openEntry`, `openCard`), roue des exemplaires (`hero` : défilement accroché, exemplaire gradé dans son boîtier `.slab-f`, flèches et clavier), historique des prix | `js/fiche.js` |
| Vues Wishlist, Valeur (`viewEvo`), Réglages (`viewData`) | `js/vues.js` |
| Démarrage (doit rester **le dernier** : il lance tout), visite guidée, cartes manuelles, mises à jour (`checkUpdate`, `applyUpdate`), garde de mise en page | `js/demarrage.js` |
Ordre de chargement : une instruction exécutée au chargement ne peut utiliser qu'une fonction d'un fichier **précédent ou du même fichier** (`tests/decoupage_t.py` vérifie le démarrage, aussi quand les fichiers arrivent lentement).

## Niveaux de vérification (choisis par l'utilisateur le 1er déc. 2026)
| Situation | Vérification |
|---|---|
| **Retouche** (texte, couleur, petit bug) | `node --check` sur les fichiers JS modifiés + `python3 tests/controle_beton.py --quick` (≈ 1,5 min) + le détecteur ou la suite concernés (`--only <partie>`) |
| **Version à publier** | contrôle complet `python3 tests/controle_beton.py` (≈ 6 min) avant de demander l'accord pour `git push` |
| **Contrôle béton** | seulement sur demande de l'utilisateur, après une grosse évolution (inchangé, voir plus bas) |

## Publier une version
1. `node tools/bump.mjs` : passe au numéro suivant (format `AAAA.MM.JJ-NNN`, date du jour) partout dans `index.html` (meta `app-version`, commentaire `APP_VERSION = '…'`, `?v=` de `styles.css`, `boot.js`, `i18n.js`, `icons.js` et de chaque `js/*.js`). Il affiche ce qu'il change et refuse, sans rien modifier, si une version est incohérente. Un nouveau fichier de code ou de styles : l'ajouter à `FILES` dans `tools/bump.mjs` et dans la page (`tests/version_t.py` et `tests/decoupage_t.py` le réclament s'il manque).
2. `MIN_VERSION` (meta `app-min-version`) : jamais touchée par `bump.mjs` ; à changer à la main seulement pour un changement critique (format de synchro).
3. `node --check` sur les JS + contrôle complet (`python3 tests/controle_beton.py`, zéro point), commit `v-NNN: …` en français, puis demander l'accord avant `git push`.

## Tests (dans `tests/`, toujours dans le dépôt, jamais seulement dans /tmp)
- `bash tests/tout.sh [--ref <dossier>] [--slow] [--selftest]` : lance **toutes** les suites ci-dessous l'une après l'autre (≈ 30 min ; ≈ 3 h avec `--slow --selftest`, dont ≈ 55 min pour `gains_t --selftest` : trop long pour une seule commande en arrière-plan limitée à 2 h, lancer alors les suites en deux fois), sorties complètes dans `$OUT` (défaut `/tmp/gv-tests`), bilan avec toutes les alertes.
- `python3 tests/controle_beton.py` : contrôle complet (≈ 6 min : 66 tâches — 24 combinaisons × données normales / vides, 16 avec 1 500 cartes, 2 de minutage — réparties sur 4 navigateurs en parallèle ; `--workers N` pour en changer, `--seq` = un seul navigateur, ≈ 22 min). `--quick` pour itérer (≈ 1,5 min), `--selftest` pour vérifier que chaque détecteur attrape un vrai bug, en passant par le mode parallèle (dont « perte » : un navigateur qui s'arrête doit être signalé), `--only <détecteur>`.
- `node tests/push_t.mjs` : notifications de prix côté serveur.
- `python3 tests/v150_t.py [--slow]` : non-régression v-150.
- Suites ciblées (module partagé `tests/commun.py` ; chacune accepte `--slow` = processeur ×6, `--selftest` = réintroduit de vrais bugs qui doivent tous être détectés, `--only <partie>`) :
  - `python3 tests/a11y_t.py [--quick]` : accessibilité (noms, alt, langue, fenêtres, contrastes AA, zones de toucher, identifiants, drapeaux).
  - `python3 tests/pentest_t.py` : test d'intrusion (sauvegarde / stockage / adresses / wishlist partagée piégés, liens dangereux, stockage plein, export tableur, fichiers démesurés).
  - `python3 tests/coll_t.py` : collection dans IndexedDB (migration, grosse collection, copies concurrentes, arrière-plan, IndexedDB absent / en panne / muet / lent, drapeaux « déjà vu »).
  - `python3 tests/scanfail_t.py` : scan avec un faux lecteur de texte (photo ratée et réussie, 3 jeux × 3 tailles).
  - `python3 tests/gains_t.py` : gains rapides du 30 nov. (`--only prix` : date des prix ; `graph` : graphique pas encore rempli ; `info` : pastilles « i » de Valeur ; `scan` : aide du scan en images, une fois au premier scan ; `extreme` : données extrêmes sur ces zones, débordements et textes cassés).
  - `python3 tests/auth_t.py` : fenêtres de compte avec un faux serveur Supabase (réussite, erreur, coupure, pas de réponse ; mise en page ; `--only recovery` : lien « mot de passe oublié » avec les vrais évènements de la bibliothèque, fenêtre prioritaire, lien inutilisable ici, « Changer le mot de passe »).
  - `python3 tests/recherche_t.py` : recherche Pokémon (`findCards`) sur un catalogue fabriqué (nom par morceau, extension par début de mot, numéro, fraction, réimpressions, écran Ajouter).
  - `python3 tests/liens_t.py` : liens eBay (réimpressions `30th-c` / `cel25c` : numéro d'origine + mot de l'édition ; carte normale inchangée).
  - `python3 tests/tirer_t.py` : tirer pour actualiser dans Ajouter (3 jeux, liste rechargée seulement si nouvelle extension, liste défilée, fenêtre, hors ligne).
  - `python3 tests/scan_document_t.py` : scan en mode document avec des photos fabriquées (`tests/cartes_synth.py`), un faux lecteur et une fausse caméra (`--only coins` : 3 jeux × 10 situations, coins à quelques px, boîtier gradé, sans carte ; `etui` : étui au rebord sombre sur bois clair, photo et direct, garde-fous, veine du bois au coin affichée (10/12 au moins) ; `apercu` : en direct au moins autant de cartes qu'à l'import (102 photos) ; `pochette` : carte argentée dans une pochette noire (< 1 %, < 0,5°), liseré jamais pris pour une pochette ; `cadre` : fenêtre des coins (cadre glissé, zoom, Maj+flèches, dernier contour vu) ; `reflets` : reflet sur le nom / numéro bloquant, ailleurs avertissement ; `importer` : photo de la galerie (orientation EXIF, 48 Mpx réduite, fichier non image et HEIC illisible → message + « Reprendre », caméra refusée ou absente → import en avant) ; `journal` : codes de raison et résumé du scan ; `image` : reconnaissance par l'image, chemin de `tools/phash.mjs` ; `flux` : zones lues, essai retourné ; `qualite`, `coins_main`, `direct` : photo seule, caméra arrêtée, refus ; `fluide` : processeur ×6 ; `reglages` ; `ecrans`).
  - `python3 tests/monprix_t.py` : « mon prix » calé sur le marché (`--only valeur` : écart suivi seulement entre ×0,2 et ×5, sinon le prix saisi ; `fiche` ; `saisie` : une référence Cardmarket suspecte n'est jamais gardée, la référence suit une carte ajoutée après la saisie).
  - `python3 tests/boitier_t.py` : cartes gradées (`--only vignette` : vignette alignée, étoile dorée en bas à gauche centrée sous le compteur, nombre seulement si plusieurs gradés, wishlist inchangée ; `meme` : étoile « 2 » sur les 2 gradées, compteur 3, alignement ; `roue` : fiche ouverte sur l'exemplaire touché, boîtier pour les gradés, carte entière centrée avec des bords ≈ 5 px, flèches, clavier, glisser, un seul exemplaire visible, liste qui suit, agrandir ; `couleurs` : une teinte par société, la même pour la note de la liste ; `extreme` : « 9+ », « Collect Aura 10 » à 320 px, roue de 12 ; `ecrans` : 320 / 412 / 1366 × thèmes × langues × Mode Safe + audit de `a11y_t`).
  - `python3 tests/reco_mesure.py [--root <dossier>] [--game pk|op|mg] [--n 8]` : taux de reconnaissance sur 240 photos fabriquées avec le vrai Tesseract (installé dans `/tmp/gv-ocr` par npm) ; sert à comparer deux versions (pas dans `tout.sh` : ≈ 5 min, mesure et non test).
  - `python3 tests/gradation_t.py` : « Vérifier pour la gradation » avec des photos fabriquées au centrage connu (`--only mesure` : 3 jeux, recto et verso, ± 1 point ; `biais` : perspective faible / moyenne / forte redressée par les 4 coins, ± 1 point, alerte seulement sur la forte, homographie sabotée détectée ; `vide` : fond uni sans carte → rectangle par défaut ; `grand` : outil des coins grand sur téléphone, bouton de coin = zoom ; 4 lignes : ligne choisie suit le doigt n'importe où, atteint le bord, loupe dans l'image ; `faces`, `bareme`, `blanchiment`, `bois` : bois / motifs mesurés, étui → « sors-la de son étui » ; `etuis` : étui qui remplit la photo, carte au bord → « Recule un peu », étui au rebord clair reconnu, verso bleu / bordure blanche étroite sans étui mesurés ; `galerie` : « Importer une photo » au recto et au verso, fichier non image / HEIC → message clair ; `camera` : caméra guidée du scan dans la fenêtre (fausse caméra) : photo auto mesurée à ± 1, reflet n'importe où → bloquée, Annuler / Importer / fermeture → caméra arrêtée ; `photo` : flou / reflet / coupée / petite, `sansbordure`, `parcours` : fiche → coins → 4 lignes (−/+, Retour aux coins, direct = résultat) → résultat, biais, proposition après scan, filtre ; `donnees` : sauvegarde piégée (dont `sk`), restauration, synchro ; `ecrans` : combinaisons, données extrêmes, textes conditionnels).
- Fichiers et versions (depuis le rangement du 29 nov.) :
  - `python3 tests/rendu_t.py --ref <dossier>` : rien n'a changé à l'écran entre une version de référence (ex. `git worktree add /tmp/ref <commit>`) et l'actuelle (HTML, mise en page, pixels ; 8 combinaisons × 17 écrans). Indispensable pour tout rangement de code.
  - `python3 tests/i18n_t.py` : textes FR/EN complets, même ordre, une clé par ligne, toute clé de `t('…')` existe.
  - `python3 tests/css_t.py` : `styles.css` chargé dans le `<head>`, jamais de page sans style, une règle par ligne, CSP.
  - `python3 tests/sw_t.py` : vrai service worker, ouverture hors ligne avec styles après installation et mises à jour.
  - `python3 tests/version_t.py` : même version partout (y compris chaque `js/*.js` présent sur le disque), `tools/bump.mjs` correct.
  - `python3 tests/decoupage_t.py` : découpage de `app.js` (`--only lignes` : chaque ligne de l'ancien `app.js` une fois et une seule, même ordre ; `page` : chaque `js/*.js` chargé une fois et commençant par `'use strict';` ; `demarrage` : démarrage et 5 onglets sans erreur, aussi en chargement lent).
- Prérequis : module Python `playwright` (`pip install playwright`) ; le navigateur utilisé est `/usr/bin/google-chrome`.
- Tout bug trouvé laisse un test permanent qui le reproduit (vérifié en échec sur l'ancienne version).

## Contrôle béton
Vérification complète après une grosse évolution, quand l'utilisateur le demande (skill `controle-beton` du compte). Étapes : inventaire des nouveautés depuis le dernier contrôle (chacune avec un test), tous les tests, contrôle dédié dans toutes les combinaisons (petit téléphone / téléphone / PC × sombre / clair × FR / EN × Mode Safe, données extrêmes, appareil ralenti), corrections puis tout relancer, mise à jour de la doc (notes du Projet, schéma, README, page de notes), sauvegarde sur une branche `sauvegarde-AAAA-MM-JJ` vérifiée sur GitHub, compte rendu (vérifié, corrigé, à surveiller, non testable et comment le valider). Zéro alerte tolérée, rapports jamais tronqués. Un test ne note jamais en dur un numéro de version ou de cache (il le lit dans le code) ; les données extrêmes font apparaître au moins une fois chaque texte conditionnel.
