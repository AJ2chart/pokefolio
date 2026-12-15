# Gleamvault — consignes pour Claude

Gleamvault (ex-Pokéfolio) : app web installable (PWA) pour suivre sa collection de cartes à collectionner (Pokémon, Magic, One Piece) — recherche, prix, scan, wishlist, comptes synchronisés. En ligne sur https://aj2chart.github.io/pokefolio/ (GitHub Pages, branche `main`).

- **Lots à faire : `docs/a-faire.md`** (fil unique ; un numéro de lot = un chantier, à faire seul, sans toucher aux autres lots).
- Décisions : `docs/decisions.md` (à lire avant un chantier ; anciennes : `docs/decisions-archive.md`). Briefs : `docs/briefs/` (un par chantier, à lire en entier avant de commencer ; retours d'expérience dans sa section RETEX).
- Notes détaillées et schéma : Projet claude.ai « Gleamvault » et page de notes https://claude.ai/artifact/GTX48nTMYfvcTdkUkd9y5a, le Projet est inaccessible d'ici, la page de notes se lit et se modifie avec les outils d'artefacts (l'utile pour développer est ici ou dans `docs/`). **Elles font foi** ; relues seulement pour un chantier d'architecture. README et page de notes : mis à jour **seulement au Contrôle béton**.
- `docs/carte-du-code.md` : quel fichier fait quoi — **à lire seulement si le chantier touche ces fichiers**.
- `docs/tests.md` : les suites de tests, leurs options, les étapes du Contrôle béton — **à lire seulement si le chantier touche ces tests**.

<!-- DÉBUT bloc commun « Façon de travailler » — identique dans Gleamvault, Carnet d'aube et Trad Journal : le modifier partout à la fois -->
## Façon de travailler (demandée par l'utilisateur, valable sur tous ses projets)
- Répondre en français, simplement : l'utilisateur n'est pas développeur. Interface, commentaires et messages de commit en français.
- **Au début d'un chantier : temps estimé et liste des commandes prévues expliquées en mots simples, en une fois.** Ensuite, n'expliquer que les commandes imprévues ou qui modifient/publient quelque chose.
- **Un chantier = un objectif, une session d'une heure au plus** ; proposer de couper en lots si c'est plus long.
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
- CSP : ni script ni bloc `<style>` dans `index.html`, jamais d'attribut `on…=` (utiliser `data-err` / `data-act` ou `addEventListener`).
- `sw.js` : cache `gleamvault-vNN` à incrémenter si `sw.js`, les icônes, le manifeste ou la liste des fichiers changent.
- Noms internes à ne pas changer (données des utilisateurs) : clés `pf_*`, base IndexedDB `pokefolio`, table `user_data`.
- Supabase : seule la clé publique est dans le code ; ne jamais y mettre de clé secrète.

## Règles d'écriture
- `js/*.js` : scripts classiques (globales partagées, sans build), chacun commence par `'use strict';` ; au chargement, n'utiliser qu'une fonction d'un fichier **précédent ou du même** (`tests/decoupage_t.py`).
- Un texte = une clé par ligne dans `i18n.js`, en FR et en EN, dans le même ordre (`tests/i18n_t.py`) ; une règle CSS par ligne au minimum ; pas de nouvelle ligne de plus de ~200 caractères (couper un gabarit après un `${`, jamais au milieu du HTML, sinon le rendu change). Exceptions : `docs/carte-du-code.md`.
- Vérification de syntaxe : `node --check` sur chaque `js/*.js`, `boot.js`, `i18n.js`, `icons.js`, `sw.js`.

## Niveaux de vérification (choisis par l'utilisateur le 1er déc. 2026)
| Situation | Vérification |
|---|---|
| **Retouche** (texte, couleur, petit bug) | `node --check` sur les fichiers JS modifiés + `python3 tests/controle_beton.py --quick` (≈ 1,5 min) + le détecteur ou la suite concernés (`--only <partie>`) |
| **Version à publier** | workflow GitHub « Contrôle complet » (≈ 10 min, lancé par l'envoi sur la branche de session) : lire seulement son bilan avant de demander l'accord pour `git push` ; en local, `--only <détecteur>` pour déboguer une alerte |
| **Contrôle béton** | sur demande de l'utilisateur (voir plus bas) |

## Publier une version
1. `node tools/bump.mjs` : passe au numéro suivant (format `AAAA.MM.JJ-NNN`, date du jour) partout dans `index.html` (meta, commentaire `APP_VERSION`, tous les `?v=` ; détail : `docs/carte-du-code.md`). Il affiche ce qu'il change et refuse, sans rien modifier, si une version est incohérente. Un nouveau fichier de code ou de styles : l'ajouter à `FILES` dans `tools/bump.mjs` et dans la page (`tests/version_t.py` et `tests/decoupage_t.py` le réclament s'il manque).
2. `MIN_VERSION` (meta `app-min-version`) : jamais touchée par `bump.mjs` ; à changer à la main seulement pour un changement critique (format de synchro).
3. `node --check` sur les JS, commit `v-NNN: …` en français, envoi sur la branche de session, workflow « Contrôle complet » à zéro point (lecture du bilan : `docs/tests.md`), puis demander l'accord avant `git push` sur `main`.

## Contrôle béton
Sur demande, après une grosse évolution : zéro alerte, rapports jamais tronqués. Un test ne note jamais en dur un numéro de version ou de cache (il le lit dans le code) ; les données extrêmes font apparaître au moins une fois chaque texte conditionnel.
