# Gleamvault — journal des décisions

Une ligne par choix tranché par l'utilisateur : la date, le quoi, le pourquoi. Le plus récent en bas.
Les notes détaillées restent dans le Projet claude.ai « Gleamvault » ; ce fichier est la référence commune au Projet et à Claude Code.

## Produit
- Nov. 2026 — Reconstruire l'app à partir de l'ébauche Perplexity (pokefolio.pplx.app), qui n'était qu'un brouillon.
- Nov. 2026 — Recherche française et anglaise séparées, bascule par drapeau : un nom français doit renvoyer les cartes françaises, pas leur traduction anglaise.
- Nov. 2026 — Utilisable sur PC et téléphone comme une app (PWA) ; l'ajout par scan depuis le téléphone est un gros plus.
- Nov. 2026 — Comptes avec synchronisation (Supabase), chacun sa collection ; usage sans compte possible sur un seul appareil. Objectif : pouvoir ouvrir l'app à d'autres, avec potentiellement beaucoup d'utilisateurs.
- Nov. 2026 — Connexion : mot de passe de 8 caractères minimum, bouton pour l'afficher, fenêtre dédiée « Mot de passe oublié ».
- 25 nov. 2026 — Renommée **Gleamvault** (ex-Pokéfolio), car l'app s'ouvrira à d'autres jeux : les textes publics ne doivent pas se limiter à Pokémon. Les noms internes (`pf_*`, base `pokefolio`, table `user_data`) restent inchangés pour ne pas casser les données.
- 25 nov. 2026 — Multi-jeux en navigation hybride (rien ne change pour qui ne collectionne qu'un jeu) ; Magic d'abord (sources les plus fiables), puis One Piece et Yu-Gi-Oh!. Un testeur de l'entourage couvre One Piece.
- 25 nov. 2026 — Pas de publication large pour l'instant.

## Technique et coûts
- Nov. 2026 — Aucun service payant pour le moment. Scan gratuit : lecture du texte dans le navigateur et reconnaissance par l'image ; le scan par IA est écarté (peut-être plus tard).
- Nov. 2026 — Pas de clé développeur eBay : prix via TCGdex / Scryfall / OPTCG, liens vers les ventes réussies eBay.
- Nov. 2026 — Code hébergé sur un dépôt GitHub public, app servie par GitHub Pages (branche `main`).
- Nov. 2026 — Nom de domaine et envoi des e-mails de connexion par un SMTP (Resend, Brevo…) : gardés de côté, à revoir après la phase de test et le travail sur l'interface.
- 29 nov. 2026 — Rangement du code sans aucun changement visible : textes dans `i18n.js` (une clé par ligne), dessins dans `icons.js`, styles dans `styles.css`, version passée partout par `tools/bump.mjs` ; pour que Claude lise et modifie le code plus facilement. `icons.js` reçoit les 5 jeux de dessins (drapeaux, onglets, Réglages, mot de passe, logo de partage), pas seulement les 2 du brief, pour qu'aucune grosse ligne de dessin ne reste dans `app.js`.
- 29 nov. 2026 — Passage de la v-152 à la version rangée : l'app range elle-même ses fichiers manquants dans le cache (parade de quelques lignes) au lieu de tester longuement ce passage unique (2 utilisateurs seulement) ; noté « à surveiller ».

## Organisation
- 22–25 nov. 2026 — Méthode « Contrôle béton » adoptée et détaillée (voir CLAUDE.md et la skill `controle-beton`).
- 25 nov. 2026 — Le Projet claude.ai sert à réfléchir et décider ; Claude Code sur le dépôt sert à développer (consignes dans `CLAUDE.md`).
- 25 nov. 2026 — Les tests sont toujours enregistrés dans `tests/` (des suites gardées seulement dans /tmp avaient été perdues).
- 29 nov. 2026 — Journal des décisions tenu dans ce fichier, pour que Claude Code y ait accès.
- 29 nov. 2026 — Les notes détaillées du projet restent privées (Projet claude.ai et page de notes), jamais dans le dépôt : il est public et lisible par tous, historique compris.
- 1er déc. 2026 — Contrôle béton : un test ne note jamais en dur un numéro de version ou de cache, il le lit dans le code (sinon il casse à chaque nouvelle version, comme `sw_t` le 30 nov.).
- 1er déc. 2026 — Contrôle béton : les données extrêmes doivent faire apparaître au moins une fois chaque texte conditionnel (sinon un bug dedans passe inaperçu, comme un « NaN » dans « Depuis le … » le 30 nov.).
- 1er déc. 2026 — app.js (3 076 lignes) découpé en 11 fichiers dans `js/`, par sections, en déplacement pur (aucune réécriture, scripts classiques, pas d'outil de build, CSP inchangée) : le code devenait trop long pour travailler vite ; `tests/decoupage_t.py` garantit qu'aucune ligne n'a été perdue ni doublée.
- 1er déc. 2026 — Trois niveaux de vérification : retouche = `node --check` + contrôle rapide + détecteur concerné ; version à publier = contrôle complet ; Contrôle béton seulement sur demande : vérifier à la mesure du risque, sans attendre 35 min pour un texte.
- 1er déc. 2026 — Contrôle complet en parallèle (4 navigateurs, ≈ 6 min au lieu de ≈ 22) : rendre la vérification d'une version assez rapide pour être faite à chaque fois.
- 1er déc. 2026 — Documentation : les notes du Projet font foi ; README et page de notes mis à jour seulement au Contrôle béton ; CLAUDE.md garde l'essentiel, les notes complètes ne sont relues que pour un chantier d'architecture.
- 1er déc. 2026 — « Vérifier pour la gradation » (idée gardée de côté, lancée) : centrage recto ET verso, bords et coins, pastille « Candidate / À vérifier » et filtre ; gratuit, tout dans le téléphone, aucune photo gardée ni envoyée, seules les mesures ; toujours « note maximale permise par le centrage », jamais une note prévue (± 1 point).
- 1er déc. 2026 — Barèmes de centrage : seulement les textes officiels (PSA lu sur sa page ; CGC et Beckett copiés par l'utilisateur, leurs pages refusant les robots), datés dans le code. Beckett indique aujourd'hui « 50/50 all around » au recto pour le 10 (et non « 50/50 dans un sens, 55/45 dans l'autre ») ; CGC ne donne aucun chiffre de centrage TCG sous 10, donc rien n'est affiché.
- 2 déc. 2026 — Scan en mode document (brief `docs/briefs/scan-document.md`) : la carte est détectée en direct, détourée et redressée avant la reconnaissance, car une photo prise au hasard puis recadrée après coup fait échouer l'empreinte d'image et la lecture du texte ; v1 d'abord, puis réglages au fil des retours d'expérience.
- 2 déc. 2026 — Les briefs de chantier sont déposés dans `docs/briefs/` pour que Claude Code y ait accès (le dépôt étant public, ils ne contiennent rien de privé).
- 2 déc. 2026 — Scan v1 : la détection des coins et le redressement sont mis en commun avec « Vérifier pour la gradation » dans `js/cardgeom.js`, écrits à la main sans OpenCV ni autre bibliothèque (demande de l'utilisateur : rien de lourd à télécharger, tout reste dans le téléphone) ; l'étape 2 attend ses retours.
- 3 déc. 2026 — Conseil du scan : « Pose la carte sur un fond uni, d'une autre couleur que son bord » plutôt que « fond uni sombre » du brief, car un fond sombre est le mauvais cas pour les cartes à bord noir (validé par l'utilisateur), et v-158 publiée avec son accord.
- 3 déc. 2026 — « Mon prix » calé sur le marché : l'écart avec Cardmarket n'est suivi que s'il reste entre ×0,2 et ×5 (sinon le prix tel que saisi), et une référence jugée suspecte par le détecteur n'est jamais gardée, car une référence aberrante (0,43 € pour 160 €) faisait afficher 29 674 € (validé par l'utilisateur).
- 3 déc. 2026 — v-160 publiée avec l'accord de l'utilisateur : carte dans un étui sur fond coloré trouvée par le scan, gradation relayée par la détection du scan sur bois / motifs, et « sors-la de son étui » au lieu d'un centrage faux (formulation proposée par Claude) ; les améliorations restantes du scan sont traitées dans une autre fenêtre.
- 3 déc. 2026 — Brief « Scan & gradation : RETEX 1 » (décidé par l'utilisateur) : journal du scan, fenêtre des coins agrandie, reflet bloquant seulement sur le nom ou le numéro, contour plus précis, et pour la gradation « mieux vaut aucune mesure qu'une mesure fausse » (étui → « Mesure incertaine, sors la carte de son étui », contour au bord de la photo → « Recule un peu »), car les premiers retours de la v-160 montraient des centrages faux sur des cartes en étui.
- 4 déc. 2026 — v-161 publiée avec l'accord de l'utilisateur, après un Contrôle béton tout au vert (photo automatique : 3 analyses stables d'affilée en plus de la ½ s, pour les téléphones lents) ; sauvegarde `sauvegarde-2026-12-04`.
- 4 déc. 2026 — Point A4 ajouté au brief RETEX 1 (photo de la galerie) ; v-162 publiée avec l'accord de l'utilisateur après les vérifications au vert.
- 6 déc. 2026 — « Importer une photo » ajouté aussi à « Vérifier pour la gradation » (demandé par l'utilisateur, qui l'y cherchait) ; v-163 publiée avec son accord après les vérifications au vert.
- 6 déc. 2026 — Caméra guidée du scan branchée sur « Vérifier pour la gradation » (choisi par l'utilisateur : photos mieux cadrées et nettes, donc mesures plus souvent acceptées) ; tout reflet sur la carte y bloque la photo automatique.
- 6 déc. 2026 — « Vérification avant gradation » mise en avant (bouton en haut de la fiche, proposition après un scan, filtre en pastilles dans la Collection) et mesure en deux temps par face (les 4 coins avec l'outil du scan → redressement, puis 4 lignes du cadre intérieur), car la fonction était cachée et la mesure faussée par une photo pas bien droite (brief `docs/briefs/gradation-centrage.md`).
- 6 déc. 2026 — Choix de Claude (à valider) : la proposition après un scan remplace le message « ajoutée » (Oui / Plus tard / Ne plus proposer) et s'arrête d'elle-même après 3 « Plus tard » de suite ; le réglage la remet ; seuils de l'alerte de biais : angle hors de 90° ± 12° ou côtés opposés dans un rapport au-delà de 1,15 (perspective moyenne acceptée, forte signalée).
- 6 déc. 2026 — Page de notes mise à jour avec les v-162 à v-164 sans attendre le Contrôle béton (exception à la règle, demandée par l'utilisateur pour qu'elle reste à jour).
- 6 déc. 2026 — Outil des coins de la gradation agrandi (≈ 72 % de la hauteur de l'écran ; bouton de coin = zoom ×4 sur ce coin, loupe plus grosse), demandé par l'utilisateur car l'image était bloquée à 220 px sur téléphone ; choix de Claude (à valider) : le scan garde son outil tel quel.
- 6 déc. 2026 — 4 lignes de la gradation : la ligne choisie suit le doigt glissé n'importe où sur la carte (plus besoin de viser la ligne près du bord de l'écran, où Android capte le geste retour) ; image et loupe recalées sur la taille réellement affichée (la ligne de droite semblait bloquée).
- 7 déc. 2026 — Brief « Améliorations du 7 déc. », lot A et B1 seulement (demandé par l'utilisateur ; B2 et le lot C attendent ses précisions).
- 7 déc. 2026 — Lien « mot de passe oublié » : la fenêtre « Nouveau mot de passe » reste prioritaire (aucune autre fenêtre ne la remplace, elle revient après un rechargement, la fermer demande « Garder l'ancien mot de passe ? »), car le lien connectait sans demander de mot de passe ; un lien qui ne peut pas aboutir ici (autre navigateur, expiré, déjà servi : la bibliothèque Supabase l'ignore alors sans rien dire) affiche un message clair.
- 7 déc. 2026 — Choix de Claude (à valider) : « Changer le mot de passe » dans la fenêtre du compte, un seul champ avec le bouton œil (pas de double saisie), comme la fenêtre du lien ; le message du lien inutilisable couvre aussi les liens de confirmation de compte (« connecte-toi simplement »), car l'adresse du lien ne dit pas lequel des deux c'est.
- 7 déc. 2026 — Recherche : le nom de l'extension n'est plus cherché qu'en début de mot (« plat » → Platine, « lati » ne sort plus toute l'extension Platine) ; le nom de la carte garde la recherche par morceau.
- 7 déc. 2026 — Liens eBay des réimpressions (Collection Classique 30 ans, Célébrations) : numéro de la carte d'origine (58, 4…) et mot de l'édition comme sur les vraies annonces (« 30th » ; « 30e / 30 ans / anniversaire » ; « célébrations »), car le numéro de l'app n'est pas imprimé sur la carte et rien n'était trouvé ; le total d'origine (/102) n'est pas connu de l'app, eBay trouve « 58/102 » avec « 58 ». Lien Cardmarket inchangé (non vérifiable d'ici).
- 7 déc. 2026 — Choix de Claude (à valider) : tirer pour actualiser sur Ajouter ne retélécharge la liste des cartes que si la petite liste des extensions a changé en ligne (Pokémon : même signature que le chargement ; One Piece : une extension inconnue), Magic affiche seulement la recherche de nouveau (Scryfall est interrogé en direct) ; hors ligne, message « Erreur réseau » existant (celui des prix parle de prix).

## Idées gardées de côté
- (aucune pour l'instant)
