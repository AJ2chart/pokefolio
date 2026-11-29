# Gleamvault — consignes pour Claude

Gleamvault (ex-Pokéfolio) : app web installable (PWA) pour suivre sa collection de cartes à collectionner (Pokémon, Magic, One Piece) — recherche, prix, scan, wishlist, comptes synchronisés. En ligne sur https://aj2chart.github.io/pokefolio/ (GitHub Pages, branche `main`).

Décisions : `docs/decisions.md` (à lire avant un chantier). Notes détaillées et schéma des connexions : documents du Projet claude.ai « Gleamvault » et page de notes https://claude.ai/artifact/GTX48nTMYfvcTdkUkd9y5a — inaccessibles depuis Claude Code : ce qui compte pour développer doit être dans ce fichier ou dans `docs/`.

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
- `index.html` : page + CSS (aucun script : la politique de sécurité CSP l'interdit ; jamais d'attribut `on…=`, utiliser `data-err` / `data-act` ou `addEventListener`).
- `app.js` : toute l'application. `boot.js` : démarrage (police, écran de lancement). `sw.js` : service worker (cache `gleamvault-vNN`, à incrémenter si `sw.js`, les icônes ou le manifeste changent).
- `supabase/*.sql` : tables et règles d'accès (lancées à la main par l'utilisateur dans Supabase). `supabase/functions/notify-prices/` : éditer `src/`, puis `node tools/build-push.mjs` génère `index.ts` (à coller dans Supabase par l'utilisateur).
- Noms internes à ne pas changer (données des utilisateurs) : clés `pf_*`, base IndexedDB `pokefolio`, table `user_data`.
- Supabase : seule la clé publique est dans le code ; ne jamais y mettre de clé secrète.
- Vérification de syntaxe : `node --check app.js`.

## Publier une version
1. Remplacer la version partout dans `index.html` (meta `app-version`, commentaire `APP_VERSION = '…'`, `?v=` de `app.js` et `boot.js`) : format `AAAA.MM.JJ-NNN`, numéro suivant.
2. `MIN_VERSION` (meta `app-min-version`) : seulement pour un changement critique (format de synchro), sinon ne pas toucher.
3. Lancer les tests (ci-dessous), commit `v-NNN: …` en français, puis demander l'accord avant `git push`.

## Tests (dans `tests/`, toujours dans le dépôt, jamais seulement dans /tmp)
- `python3 tests/controle_beton.py` : contrôle complet (≈ 22 min). `--quick` pour itérer, `--selftest` pour vérifier que chaque détecteur attrape un vrai bug, `--only <détecteur>`.
- `node tests/push_t.mjs` : notifications de prix côté serveur.
- `python3 tests/v150_t.py [--slow]` : non-régression v-150.
- Suites ciblées (module partagé `tests/commun.py` ; chacune accepte `--slow` = processeur ×6, `--selftest` = réintroduit de vrais bugs qui doivent tous être détectés, `--only <partie>`) :
  - `python3 tests/a11y_t.py [--quick]` : accessibilité (noms, alt, langue, fenêtres, contrastes AA, zones de toucher, identifiants, drapeaux).
  - `python3 tests/pentest_t.py` : test d'intrusion (sauvegarde / stockage / adresses / wishlist partagée piégés, liens dangereux, stockage plein, export tableur, fichiers démesurés).
  - `python3 tests/coll_t.py` : collection dans IndexedDB (migration, grosse collection, copies concurrentes, arrière-plan, IndexedDB absent / en panne / muet / lent, drapeaux « déjà vu »).
  - `python3 tests/scanfail_t.py` : scan avec un faux lecteur de texte (photo ratée et réussie, 3 jeux × 3 tailles).
  - `python3 tests/auth_t.py` : fenêtres de compte avec un faux serveur Supabase (réussite, erreur, coupure, pas de réponse ; mise en page).
- Prérequis : module Python `playwright` (`pip install playwright`) ; le navigateur utilisé est `/usr/bin/google-chrome`.
- Tout bug trouvé laisse un test permanent qui le reproduit (vérifié en échec sur l'ancienne version).

## Contrôle béton
Vérification complète après une grosse évolution, quand l'utilisateur le demande (skill `controle-beton` du compte). Étapes : inventaire des nouveautés depuis le dernier contrôle (chacune avec un test), tous les tests, contrôle dédié dans toutes les combinaisons (petit téléphone / téléphone / PC × sombre / clair × FR / EN × Mode Safe, données extrêmes, appareil ralenti), corrections puis tout relancer, mise à jour de la doc (notes du Projet, schéma, README, page de notes), sauvegarde sur une branche `sauvegarde-AAAA-MM-JJ` vérifiée sur GitHub, compte rendu (vérifié, corrigé, à surveiller, non testable et comment le valider). Zéro alerte tolérée, rapports jamais tronqués.
