# Gleamvault — décisions archivées

Décisions de `docs/decisions.md` qui ne servent plus au quotidien (annonces de versions, règles reprises dans `CLAUDE.md`, décisions ponctuelles appliquées), déplacées ici sans rien supprimer (même format : la date, le quoi, le pourquoi ; le plus récent en bas). À relire seulement pour retrouver l'origine d'un choix.

## Technique et coûts (archivé le 7 déc. 2026)
- 29 nov. 2026 — Rangement du code sans aucun changement visible : textes dans `i18n.js` (une clé par ligne), dessins dans `icons.js`, styles dans `styles.css`, version passée partout par `tools/bump.mjs` ; pour que Claude lise et modifie le code plus facilement. `icons.js` reçoit les 5 jeux de dessins (drapeaux, onglets, Réglages, mot de passe, logo de partage), pas seulement les 2 du brief, pour qu'aucune grosse ligne de dessin ne reste dans `app.js`.
- 29 nov. 2026 — Passage de la v-152 à la version rangée : l'app range elle-même ses fichiers manquants dans le cache (parade de quelques lignes) au lieu de tester longuement ce passage unique (2 utilisateurs seulement) ; noté « à surveiller ».

## Organisation (archivé le 7 déc. 2026)
- 22–25 nov. 2026 — Méthode « Contrôle béton » adoptée et détaillée (voir CLAUDE.md et la skill `controle-beton`).
- 25 nov. 2026 — Le Projet claude.ai sert à réfléchir et décider ; Claude Code sur le dépôt sert à développer (consignes dans `CLAUDE.md`).
- 25 nov. 2026 — Les tests sont toujours enregistrés dans `tests/` (des suites gardées seulement dans /tmp avaient été perdues).
- 29 nov. 2026 — Journal des décisions tenu dans ce fichier, pour que Claude Code y ait accès.
- 1er déc. 2026 — Contrôle béton : un test ne note jamais en dur un numéro de version ou de cache, il le lit dans le code (sinon il casse à chaque nouvelle version, comme `sw_t` le 30 nov.).
- 1er déc. 2026 — Contrôle béton : les données extrêmes doivent faire apparaître au moins une fois chaque texte conditionnel (sinon un bug dedans passe inaperçu, comme un « NaN » dans « Depuis le … » le 30 nov.).
- 1er déc. 2026 — app.js (3 076 lignes) découpé en 11 fichiers dans `js/`, par sections, en déplacement pur (aucune réécriture, scripts classiques, pas d'outil de build, CSP inchangée) : le code devenait trop long pour travailler vite ; `tests/decoupage_t.py` garantit qu'aucune ligne n'a été perdue ni doublée.
- 1er déc. 2026 — Trois niveaux de vérification : retouche = `node --check` + contrôle rapide + détecteur concerné ; version à publier = contrôle complet ; Contrôle béton seulement sur demande : vérifier à la mesure du risque, sans attendre 35 min pour un texte.
- 1er déc. 2026 — Contrôle complet en parallèle (4 navigateurs, ≈ 6 min au lieu de ≈ 22) : rendre la vérification d'une version assez rapide pour être faite à chaque fois.
- 1er déc. 2026 — Documentation : les notes du Projet font foi ; README et page de notes mis à jour seulement au Contrôle béton ; CLAUDE.md garde l'essentiel, les notes complètes ne sont relues que pour un chantier d'architecture.
- 2 déc. 2026 — Les briefs de chantier sont déposés dans `docs/briefs/` pour que Claude Code y ait accès (le dépôt étant public, ils ne contiennent rien de privé).
- 4 déc. 2026 — v-161 publiée avec l'accord de l'utilisateur, après un Contrôle béton tout au vert (photo automatique : 3 analyses stables d'affilée en plus de la ½ s, pour les téléphones lents) ; sauvegarde `sauvegarde-2026-12-04`.
- 4 déc. 2026 — Point A4 ajouté au brief RETEX 1 (photo de la galerie) ; v-162 publiée avec l'accord de l'utilisateur après les vérifications au vert.
- 6 déc. 2026 — Page de notes mise à jour avec les v-162 à v-164 sans attendre le Contrôle béton (exception à la règle, demandée par l'utilisateur pour qu'elle reste à jour).
- 7 déc. 2026 — v-168 publiée avec l'accord de l'utilisateur (lot A + B1 du brief « Améliorations du 7 déc. »), après le contrôle complet à 0 point et les captures 320 / 412 / 1366.
- 7 déc. 2026 — v-169 publiée avec l'accord de l'utilisateur (cartes gradées en boîtier, brief `boitier-gradees.md`), après le contrôle complet à 0 point et les captures 320 / 412 / 1366.
- 7 déc. 2026 — v-170 publiée avec l'accord de l'utilisateur : carte entière dans le boîtier des cartes gradées (le bas était coupé en v-169), après le contrôle complet à 0 point.
