# Gleamvault — brief « Améliorations du 7 déc. »

Préparé le 7 déc. 2026 à partir de la liste de l'utilisateur. Diagnostic fait en lisant le code (v-164) : les causes indiquées sont **probables**, à confirmer par un test qui échoue avant de corriger. Lot A en premier (bugs), puis lot B. Le lot C n'est **pas** à coder tant que l'utilisateur ne l'a pas cadré.

## Lot A — Corrections

### A1. Lien « Mot de passe oublié » qui connecte sans demander de nouveau mot de passe
Constat : en cliquant le lien reçu par e-mail, l'utilisateur est connecté directement, sans fenêtre pour saisir un nouveau mot de passe.
Pistes vues dans le code (`js/compte.js`) :
- `openRecovery` est ouverte par `setTimeout(openRecovery,0)` sur l'évènement `PASSWORD_RECOVERY`, **mais il n'y a qu'une seule fenêtre à la fois** (`openModal` remplace le contenu de `#modalRoot`) : toute fenêtre ouverte juste après (synchro `syncNow(true)` lancée sur le même évènement, nouveautés, visite guidée, proposition…) l'efface sans bruit.
- La fenêtre se ferme par ✕, Échap ou un toucher à côté : l'utilisateur reste connecté avec l'ancien mot de passe.
- Flux PKCE : le type `PASSWORD_RECOVERY` n'est connu que si le lien est ouvert **dans le même navigateur** que celui où la demande a été faite (le « code verifier » est stocké localement). Lien ouvert ailleurs (autre appareil, navigateur intégré de l'appli mail) : soit échec, soit simple connexion. Vérifier ce que fait supabase-js 2.119.2 dans ce cas.
À faire :
- Reproduire avec le faux serveur de `tests/auth_t.py` (évènement `PASSWORD_RECOVERY` suivi d'une synchro et d'une autre fenêtre).
- Mémoriser « réinitialisation en cours » (drapeau en mémoire + `sessionStorage`) dès l'évènement ou dès qu'on voit `type=recovery` dans l'adresse ; tant qu'il est levé, la fenêtre « Nouveau mot de passe » reste prioritaire : aucune autre fenêtre ne la remplace, elle se rouvre si elle a été écrasée, et la fermer sans enregistrer demande confirmation (« Garder l'ancien mot de passe ? »).
- Si le lien est ouvert dans un autre navigateur et ne peut pas aboutir : message clair (« Ouvre le lien sur l'appareil où tu as fait la demande, ou redemande un lien ici ») au lieu d'un silence.
- **Nouveau : « Changer le mot de passe »** dans Réglages > Compte, quand on est connecté (même fenêtre que `openRecovery` : 8 caractères minimum, bouton œil, double saisie ou œil au choix de Claude, message de réussite). Le champ ne doit pas être caché par le clavier sur téléphone.
- Tests : évènement de récupération + fenêtre concurrente → la fenêtre du mot de passe reste ; fermeture → confirmation ; changement depuis Réglages (réussite, erreur, coupure) ; FR / EN ; 320 px.

### A2. Recherche « Lati » qui sort Nénupiot et d'autres cartes sans rapport
Cause probable (`findCards` dans `js/scan.js`) : chaque mot cherché est comparé avec `includes` à un texte qui contient **le nom de la carte et le nom de l'extension**. « lati » est dans « P**lati**ne » : toute l'extension Platine remonte (dont Nénupiot), derrière Latias / Latios.
À faire :
- Pour le **nom de l'extension** (et son nom alternatif), ne retenir que les mots qui **commencent** par le terme cherché (« plat » trouve Platine, « lati » non). Le nom de la carte garde la recherche actuelle (une partie du nom suffit).
- Vérifier que les recherches existantes marchent toujours : nom + extension (« dracaufeu 151 »), numéro, fraction (« 58/102 »), réimpressions Collection Classique, recherche dans une extension, « Aucun résultat » et compte dans les autres langues (`renderNoResults`), et le scan (`findCards` y sert aussi).
- Test permanent : « lati » → seulement des Latias / Latios ; « plat » → l'extension Platine ; plus les cas ci-dessus.

### A3. Réimpressions « 30 ans » introuvables sur eBay depuis les liens
Cause probable (`ebayUrl` dans `js/interface.js`) : pour Pokémon, la recherche = nom + **numéro de l'app** (`printedNum`, ex. « 014/025 ») sans nom d'extension. Or une réimpression `30th-c` porte **le numéro d'origine** (ex. 58/102, voir `SCRYDEX_NUM`), et les vendeurs écrivent « 30 ans », « 30th anniversary », « Collection Classique »… La recherche ne trouve donc rien.
À faire :
- Pour les jeux de réimpression (`isReprintSet` : `30th-c`, `cel25c*`) : utiliser le **numéro imprimé sur la carte** quand on le connaît, et ajouter un mot-clé d'édition adapté à la langue (à choisir en regardant de vraies annonces : par ex. « 30th » / « 30 ans », « celebrations » / « célébrations »). Faire la même vérification pour `30th` (non réimpression) et les extensions à numéro spécial.
- Même règle pour le lien Cardmarket si le problème s'y retrouve.
- Test permanent : URL eBay générée pour une carte `30th-c`, une `cel25c`, une carte normale (inchangée).
- À valider par l'utilisateur : 3 liens « 30 ans » qui ouvrent des ventes de la bonne carte.

## Lot B — Confort

### B1. Tirer pour actualiser dans l'onglet Ajouter
Le geste existe déjà pour Collection, Wishlist et Valeur (`js/onepiece.js`, « pull to refresh ») mais pas pour Ajouter.
- L'étendre à Ajouter, pour les 3 jeux : relance la recherche en cours (ou l'accueil d'Ajouter), et recharge l'index des cartes si une version plus récente existe (nouvelles extensions). Pas de prix actualisés ici.
- Le geste ne doit pas partir quand on fait défiler une liste de résultats vers le haut (seulement tout en haut, comme ailleurs), ni pendant un scan ou une fenêtre ouverte. Hors ligne : message existant.
- Tests : geste sur Ajouter (3 jeux), liste défilée → pas d'actualisation, hors ligne, appareil ralenti.

### B2. Signe distinctif pour les cartes gradées — **à préciser par l'utilisateur avant de coder**
Aujourd'hui une carte gradée a une petite étiquette texte (`.gbadge`, ex. « PSA 10 ») sur la vignette et dans la fiche. Attente probable : la repérer d'un coup d'œil (cadre façon boîtier gradé, couleur par société, icône). Attendre la réponse de l'utilisateur.

## Lot C — À cadrer avant tout code
- **C1. Produits scellés** (boosters, displays, ETB, coffrets…) dans le catalogue, avec un choix « Cartes / Produits scellés » dans la recherche. Question bloquante : la **source gratuite** du catalogue et des prix (TCGdex ne couvre pas le scellé). Étude à faire dans le Projet avant tout code.
- **C2. Peaufiner la gradation** : attendre la liste des points précis de l'utilisateur (à noter dans la section RETEX de `gradation-centrage.md`).

## Règles communes
- `git pull` d'abord, branche `ameliorations-7-dec`.
- CSP inchangée, aucun `on…=`, aucune bibliothèque nouvelle. Chaque texte en FR et en EN (`tests/i18n_t.py`).
- Chaque point laisse un test permanent dans `tests/`, vérifié en échec sur l'ancienne version.
- Version à publier : contrôle complet `python3 tests/controle_beton.py`, captures 320 / 412 / 1366 sombre / clair, puis **attendre l'accord de l'utilisateur** avant `git push` sur `main`.
- Ligne datée dans `docs/decisions.md` pour chaque choix tranché.

## RETEX
_Retours à noter ici (date, ce qui a marché ou pas)._
- 7 déc. 2026 (lot A + B1, branche `claude/serene-knuth-jhmao1` : la session ne pouvait pousser que là) :
  - A1 : cause principale trouvée dans supabase-js 2.119.2 (`_isPKCECallback`) : sans la clé locale de la demande (lien ouvert dans un autre navigateur, ex. l'app installée sur iPhone et Safari), le `?code=` est **ignoré sans erreur** et un navigateur déjà connecté le reste avec l'ancien mot de passe. Désormais message clair. Fenêtre prioritaire en plus (drapeau `pf_recov` dans `sessionStorage`). Tests : `auth_t --only recovery` (6 sabotages).
  - A2 : cause confirmée (« lati » dans « Platine »). `recherche_t`.
  - A3 : cause confirmée, et pire pour `cel25c` : le numéro TCGdex « 4_A » partait tel quel. `liens_t`. À valider par l'utilisateur sur 3 vrais liens.
  - B1 : `tirer_t` (3 jeux, liste défilée, fenêtre, hors ligne, `--slow`).
  - A3 validé par l'utilisateur le 7 déc. 2026 (v-168 en ligne) : les liens eBay « 30 ans » ouvrent des ventes de la bonne carte.
  - Piège de test : `pg.evaluate("f=()=>…")` exécute la fonction renvoyée ; finir par `;0`.
