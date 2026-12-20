# Gleamvault — brief « RETEX 2 : gradation sur photos de vendeurs »

Préparé le 18 déc. 2026 à partir du carnet de tests du 18 déc. (cas 1 à 5, annonces eBay ; détail complet dans le Projet claude.ai). À lire avec `docs/briefs/gradation-deux-modes.md` et le lot C de `docs/briefs/scan-retex-1.md`.

**Constat :** sur le cas de référence (Noctali, bordure jaune, scan), une fois le contour corrigé à la main, la mesure est juste (≈ 51/49). Les défauts viennent de deux étapes : **le contour de la carte** (faux dans 4 cas sur 5) et **les bordures non jaunes** (3 cartes holo récentes sur 3 classées « sans bordure » à tort). Le reste concerne l'affichage.

**Photos de test :** dans `tests/photos/retex2/` (voir `LISEZMOI.md` : captures d'écran et images d'origine WebP ; le recto du Noctali et le verso WebP du Dracaufeu manquent encore). Chacune devient un test permanent avec le résultat attendu.

| Fichier | Cas | Attendu |
|---|---|---|
| `noctali-recto-scan` | 5 | contour juste sans aide ; G/D et H/B à ± 1 de 51/49 et 51/49 |
| `noctali-verso-scan` | 1 | mesuré (pas de « Recule un peu ») |
| `pikachu-asc-recto-biais` | 2 | alerte de biais ; bordure argentée trouvée ou « place les lignes », jamais « sans bordure » |
| `pikachu-asc-verso` | 2 | pas d'alerte « bords courbés » si le contour est seulement en trapèze |
| `dracaufeu-obf-recto-toploader` (capture et WebP 1200 px) | 3 | carte trouvée dans le toploader + avertissement plastique ; jamais « Carte trop petite » ni impasse |
| `dracaufeu-obf-verso` (capture et WebP) | 3 | même résultat dans les deux modes, G/D ≈ 53–55 |
| `dracolosse-asc-recto-presentoir` | 4 | carte trouvée dans le présentoir ; bordure sombre trouvée ; H/B ≈ 65–70 avec avertissement « bas peut-être caché » |
| `dracaufeu-mew-recto-toploader-capture` | A6 | carte trouvée dans le toploader et sa pochette, mesurée (pas de refus) ; marge selon la qualité, pas d'office |
| `dracaufeu-151-recto-toploader` (petite image) | 6 | jamais de retour à l'import sans choix ; message adapté au vendeur ; « image trop petite » si c'est le vrai motif |

## Étape 0 — Labo de gradation (demande de l'utilisateur, 19 déc.)

Avant le lot A : une page de test à part pour enchaîner les photos sans passer par la Wishlist.

- **Page `labo.html`**, non reliée à l'app (aucun lien, `noindex`), qui charge **le même moteur** que la gradation (aucune copie de code). Utilisable sur téléphone et sur ordinateur.
- **Import de plusieurs photos d'un coup** (sélection multiple dans la galerie, glisser-déposer sur ordinateur). Chaque photo est traitée seule, recto ou verso détecté ou choisi d'un tap.
- **Pour chaque photo, sur une ligne** : vignette avec le contour et les 4 lignes dessinés, ratios G/D et H/B, marge, messages et codes de raison (étui, trop petite, sans bordure, biais, bords courbés…), temps de calcul.
- **Verdict en un tap** : « Contour juste / faux », « Lignes justes / fausses ». En cas de faux : correction des coins et des lignes à la main (outils existants), qui donne la **valeur de référence**.
- **Bilan en haut** : contours justes x/y, lignes justes x/y, écart moyen entre mesure automatique et référence.
- **Export d'un fichier JSON** (nom du fichier photo, verdicts, références, mesures ; **aucune photo**) : l'utilisateur l'envoie, Claude Code le range dans `tests/photos/retex2/` avec les photos, et il devient le résultat attendu du banc permanent. Les photos ne quittent pas le téléphone.
- Publier la page demande l'accord de l'utilisateur, comme toute mise en ligne.
- **Critère de fin** : toutes les photos actuelles de `tests/photos/retex2/` passent dans le labo en une seule importation, le bilan et l'export fonctionnent, et le test permanent vérifie que le labo et la gradation de l'app donnent exactement les mêmes chiffres sur ces photos.

## Lot A — Contour de la carte (bloquant)

- **A1. Marge fine d'un scan (cas 1).** Un contour 63/88 net, qui ne touche aucun bord, avec une marge fine (2–4 %) et régulière sur fond uni, est un scan, pas un étui : il est mesuré. On refuse toujours un contour qui touche vraiment un bord ou que `cgRim` reconnaît comme un étui.
- **A2. Contours imbriqués (cas 3 et 4).** En gradation, ne jamais retenir un contour dont les proportions s'écartent de plus d'environ 5 % de 63/88 après redressement. Chercher le contour intérieur aux bonnes proportions (toploader, présentoir, étui). La carte est derrière du plastique : afficher « Carte derrière du plastique : mesure moins sûre » et élargir la marge.
- **A3. Un côté décalé (cas 5 et 3).** Sur le Noctali, le côté gauche est à environ 30 px dans la bordure jaune, et le bas descend sur l'ombre du scan. Sur le WebP du Dracaufeu, le côté gauche est sur le bois. Pistes : affiner chaque côté sur la photo en pleine résolution (comme le lot B du RETEX 1) ; refuser un côté qui n'est pas parallèle à l'opposé ou qui coupe une zone de couleur uniforme (la bordure jaune) ; vérifier que les 4 coins tombent sur les coins arrondis.
- **A4. Jamais d'impasse (cas 3).** Quand la détection échoue ou que la photo est jugée inutilisable, toujours proposer « Placer les coins à la main » et « Passer le recto ». « Carte trop petite » sur le WebP 1200 px du Dracaufeu est faux : trouver pourquoi (contour retenu, taille de décodage du WebP, seuil). En mode photos du vendeur, remplacer « rapproche-toi » par « Carte trop petite sur cette image : demande au vendeur une photo plus proche ». Même chose pour l'étui (cas 6, Dracaufeu-ex 151 en toploader) : « sors la carte de son étui » devient « Carte dans un étui : demande au vendeur une photo hors étui », avec « Continuer quand même » (mesure à marge élargie, marquée « carte en étui ») au lieu du retour à l'import.
- **A6. Cartes en étui en mode photos du vendeur (décision de l'utilisateur, 19 déc.).** On mesure quand même une carte en toploader, en pochette ou en présentoir. La marge n'est **pas** élargie d'office parce qu'il y a un étui : elle dépend de ce qui est mesuré sur la photo (résolution de la carte, netteté, reflet sur une bordure, confiance dans le contour, double bord du plastique). Objectif : une photo nette prise de face, même en toploader, a une marge aussi serrée qu'une carte nue ; avertissement et marge large seulement pour les photos de mauvaise qualité, et avec la raison précise (« reflet sur le bord gauche », « image trop petite »). Recherche du contour de l'intérieur vers l'extérieur : toploader → pochette → carte (le plus intérieur aux proportions 63/88, coins arrondis, 1 à 2 mm plus petit que la pochette). Reflet sur une bordure → ce côté seulement est marqué incertain. **Banc** : 20 à 30 photos d'annonces en étui fournies par l'utilisateur dans `tests/photos/retex2/etuis/` ; taux de contours justes et écart de mesure suivis avant et après chaque changement. Pour calibrer la marge : quelques cartes photographiées en étui **et** hors étui, ou des cartes gradées dont la sous-note de centrage est connue.
- **A5. Reproductibilité (cas 3).** La même photo de verso a donné G/D 54,5/45,5 en mode Collection et 56,7/43,3 en mode Wishlist, avec ± 1,0. Le brief deux modes prévoit un seul moteur : trouver l'écart. Test permanent : chaque photo de `retex2/` analysée 5 fois dans chaque mode donne des résultats dans la marge annoncée.

## Lot B — Bordures non jaunes (bloquant)

- **B1. Bordures argentées, grises ou sombres** (illustrations rares spéciales d'Écarlate et Violet, cas 2, 3 et 4). La détection du cadre intérieur doit trouver une bande uniforme, même peu contrastée et holo, sur les 4 côtés. « Sans bordure » n'est affiché que si le contour est sûr **et** qu'aucune bande n'est trouvée sur les 4 côtés. Sinon : « Bordure non trouvée : place les lignes à la main ».
- **B2. Aimantation des lignes manuelles.** Une ligne déplacée au doigt se colle au contraste le plus net à quelques pixels. Texte d'aide avec un petit schéma : « la bordure, c'est la bande unie tout autour de l'illustration ». L'utilisateur s'est trompé deux fois sur le Dracolosse.
- **B3. Marge honnête.** Lignes placées à la main → marge élargie et mention « lignes placées à la main ». Bordure de moins d'environ 15 px sur l'image, ou carte derrière du plastique → marge élargie (≈ ± 3 sur le Dracolosse). Écart au-delà d'environ 75/25 → « Vérifie la ligne du haut » (avertir, jamais bloquer : un vrai 65/35 existe).
- **B4. Bord caché (cas 4).** Quand un bord de la carte touche directement un décor (présentoir, étui) sans fond visible, prévenir : « Le bas de la carte est peut-être caché : mesure haut/bas incertaine ».
- **B5. « Bords courbés » à tort (cas 2).** Ne pas confondre une perspective (trapèze, corrigée par le redressement) avec une déformation de l'objectif.

## Lot C — Affichage et parcours (gênant)

- **C1. Verso seul.** Sans recto mesuré, aucune note en vert : couleur neutre et texte « Verso compatible PSA 10 · recto non mesuré ». Jamais « Candidate ».
- **C2. Couleurs des notes.** Vert seulement pour la note maximale de la société ; une note plus basse (BGS 6) en orange ou en rouge. CGC donne une note chiffrée sous 10, comme PSA et BGS.
- **C3. Sens du G/D (cas 2).** Vérifier que G est bien la bordure gauche ; si la plus grande valeur est mise en premier, corriger l'affichage.
- **C4. Alerte de biais (cas 2).** Afficher sous l'alerte la photo avec le contour trouvé et l'écart (« angle 21°, tolérance 12° »).
- **C5. Accès depuis Ajouter.** Une fois la carte identifiée, proposer « Vérifier pour la gradation (photos d'une annonce) » : mode photos du vendeur, sans ajout à la collection, puis « Ajouter à la wishlist / à la collection ».
- **C6. Captures d'écran.** En mode photos du vendeur, reconnaître une capture (barre d'état, bandes noires) et la recadrer avant la détection. Carte de moins d'environ 600 px de large → marge élargie et conseil « Sur eBay, ouvre l'annonce dans le navigateur et enregistre la photo en grand ». Ne jamais refuser une capture.
- **C7. Détails.** Un dos de carte importé à l'étape recto → « Ceci ressemble au verso : l'utiliser pour le verso ? ». Carte importée différente de la fiche → avertissement discret.

## Règles communes

- Ordre : lot A, puis B, puis C. Compte rendu à la fin de chaque lot.
- Chaque point laisse un test permanent, vérifié en sabotant le calcul.
- Non-régression : les jeux du RETEX 1 (12 étuis, 36 photos sans étui, 102 photos du scan, 24 pochettes noires) et le test `--only precision` restent au même niveau ou mieux.
- À la fin des 3 lots : **Contrôle béton**, puis accord de l'utilisateur avant `git push`.

## RETEX

_Retours à noter ici (date, ce qui a marché ou pas)._

- **20 déc. 2026 — étape 0 faite** (non publiée) : `labo.html` + `labo/labo.js` + `labo/labo.css`. Le labo lit `index.html` et charge `i18n.js`, `js/etat.js`, `js/cardgeom.js`, `js/gradation.js` avec leur `?v=` : même moteur, même version que l'app, aucune copie. Choix du mode (photos du vendeur / carte en main) avant l'import ; recto / verso d'après le nom du fichier ou la couleur de la bordure, changé d'un tap ; vignette (contour turquoise, lignes roses, tap = grande vue) ; ratios, marge, codes de raison (`etui`, `recule`, `small`, `cut`, `nocard`, `blur`, `glare`, `read`, `heic`, `biais` avec l'angle, `sans-bordure`, `bords-courbes`), temps de calcul ; verdicts en un tap ; « faux » → outil des coins puis éditeur des lignes de l'app → référence ; bilan ; export `labo-gradation-AAAA-MM-JJ.json` (aucune image). `sw.js` laisse passer la page (sinon l'app installée s'affichait à sa place), cache v20. Test `tests/labo_t.py` (5 parties, 10 sabotages attrapés) : les 9 photos en une importation, labo = app au chiffre près dans les deux modes (plus une photo fabriquée recadrée au ras, pour que le mode compte vraiment).
- **Point de départ du lot A** (mesure automatique du labo, mode photos du vendeur, moteur v-190) : aucune photo sur 9 n'a encore le résultat attendu. `dracaufeu-151` et `dracaufeu-mew` (toploader) : refus `etui` ; `dracaufeu-obf` capture : mesurée mais `sans-bordure` (lignes par défaut) ; `dracaufeu-obf` WebP : `small` (le faux « Carte trop petite » de A4) ; verso `dracaufeu-obf` : `blur` ; `dracolosse` présentoir : `biais` (côtés ×1,16) et `sans-bordure` ; `noctali-verso` : `recule` (A1) ; `pikachu` recto : `biais` 29,9° et `sans-bordure` ; `pikachu` verso : 60,2/39,8 · 52,4/47,6 ± 1,8 avec `bords-courbes` (B5), contour à vérifier. Verdicts « contour juste / faux » à donner par l'utilisateur dans le labo, puis export rangé ici comme résultat attendu du banc.
- Manquent toujours : `noctali-recto-scan` et `dracaufeu-obf-verso.webp`.
- **20 déc. 2026 (soir) — premiers verdicts de l'utilisateur** (`tests/photos/retex2/references.json`, 8 photos dont 5 nouvelles : Pharamp, Pikachu de face, Dracolosse sur fond sombre et sur fond blanc, recto du Noctali en scan) : 7 contours sur 7 jugés faux, 7 références à la main ; écart moyen auto ↔ référence 9,3 points (0,8 à 22). Dracolosse présentoir : référence H/B 68,6/31,4 (attendu 65–70). Noctali recto : mesure auto 52,8/65,5 avec une marge absurde de ± 14,1 (« bords courbés » à 21 px), pas encore jugé. Labo retouché le même jour : lignes bougées → verdict « Lignes : fausses » tout seul ; « coins corrigés » seulement si un coin a vraiment bougé ; export avec `coinsMain` / `lignesMain`. Reste : `dracaufeu-obf-verso.webp`.
- **20 déc. 2026 — lot A coupé en 3 morceaux d'une heure** : A-1 (banc permanent, A1, A3), A-2 (A2 + A6, étuis), A-3 (A4, A5).
- **A-1 fait le 20 déc.** (non publié) : banc `tests/retex2_t.py` (état au départ : 8/14 mesurées, 1 contour juste sur 7, 1 attendu du brief sur 5). **A1** : la cause des scans refusés était la capture d'écran : bandes noires (barre d'état, galerie) au-dessus du scan blanc, dont le rectangle touche les bords → « recule » ou « étui ». `gcBars` les retire avant la détection, en mode photos du vendeur seulement (morceau de C6, fait ici car c'est la cause de A1) ; une carte sur fond sombre n'est pas touchée. **A3** : `gcSideFix` ramène sur la carte un côté posé sur l'ombre du scan (bande d'une autre couleur que les trois autres, passage net à moins de 2,5 mm, et la couleur de bordure retrouvée derrière ; ce dernier point évite de déplacer une bordure fine qui laisse voir l'illustration, régression trouvée par `gradation_t --only etuis`). Résultats : Noctali recto « étui » → 51,2/48,8 · 52,2/47,8 ± 1,3 (attendu ≈ 51/49 ; H/B à 0,2 point au-delà de la tolérance ± 1) ; Pikachu de face : coins de 6,65 à 1,38 % de la référence ; verso Dracaufeu OBF « flou » → mesuré. Non résolus : Noctali verso « reflet » (blanc imprimé de la Pokéball pris pour un reflet : relève de A6), Pikachu verso (bon contour mais deux côtés sans bande nette : « sans bordure »). Deux alertes du banc à trancher par l'utilisateur : `dracaufeu-obf-recto-toploader-capture` mesurée (lignes par défaut, chiffres faux) → « recule » ; `pharamp` coins de 22,65 à 27,32 % de la référence (faux avant comme après). `gradation_t` complet, `labo_t`, contrôle rapide : 0.
