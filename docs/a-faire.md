# À faire — fil unique des chantiers

Source unique des lots à faire. Quand l'utilisateur donne un numéro de lot, fais ce lot seulement, respecte son critère de fin, et ne touche à aucun autre lot. Si un lot n'a pas de brief dans `docs/briefs/` ou si un point n'est pas clair, demande avant de coder.

**Idées qui arrivent en cours de route** : une idée rejoint un lot seulement si elle touche le même écran ou le même code **et** ne change pas le critère de fin du lot. Sinon elle va dans « 8. Plus tard ». Vérifie les deux conditions à chaque ajout.

**Statut au 15 déc. 2026** : v-183 en ligne (lot 1, prix plus fiables). Lot 2 : 1a publiée (données du scellé, chaque nuit) ; 1b, 1c et 1d faites, contrôle béton du 15 déc. terminé à 0 (sauvegarde `sauvegarde-2026-12-15`), **publiées en v-184 le 15 déc.** ; 1e (langue de l'exemplaire) publiée en v-185, 1f (fiche comme une carte, Ajouter aligné) en v-186 le 15 déc. ; `notify-prices` redéployée dans Supabase par l'utilisateur le 15 déc. Reste à l'utilisateur : lire les CGU de Cardmarket, essai sur téléphone.

---

## 1. Fiabilité des prix

- **Objectif** : les variations (liste « Hausses », graphique, plus-values) sont justes.
- **Cas de test** : Groudon ×2 (111/103), Raikou-ex (136/103), Élekable (108/103), Méga-Sarmuraï-ex (118/103), cartes de Règne Delta. Les valeurs affichées sont des « mon prix » ; les hausses démesurées viennent de prix Cardmarket faux enregistrés tels quels dans l'historique.
- **Règles validées par l'utilisateur le 9 déc.** :
  - ne jamais enregistrer dans l'historique un prix jugé suspect (`priceCheck`) ;
  - une série d'historique par version (normale, reverse, holo) : un changement de version repart à zéro ;
  - au plus un point par jour et par carte, sur 1 an ;
  - variation et écart calculés sur la valeur affichée (même prix) ;
  - une hausse au-delà de × 5 en 7 jours est signalée « à vérifier », pas classée en tête ;
  - seuil d'écart minimal en euros pour le classement (valeur à choisir, puis notée dans `docs/decisions.md`).
- **Fichiers probables** : `js/prix.js` (`change7`, `pushHistory`), `js/vues.js` (`viewEvo`).
- **Fait le 14 déc.** (non publié) : seuil de 0,50 € ; `pushHistory` n'enregistre plus de prix suspect et garde 1 an ; `move7` calcule variation et écart sur la valeur affichée en ignorant les vieux points suspects ; série remise à zéro au changement de version (fiche et synchro) ; « à vérifier » classé en dernier ; test `tests/prix_t.py` (9 sabotages attrapés). Les 4 cartes sont reproduites avec des données fabriquées : à confirmer sur les vraies cartes de l'utilisateur après publication.
- **1g. Logo de l'extension** (demande de l'utilisateur du 16 déc.) — fait le 16 déc. : `tools/scelle-pk.mjs` ajoute le logo FR / EN de TCGdex à chaque extension du fichier de la nuit (134 extensions sur 144 en ont un) ; `sealedArt` (`js/scelle.js`) l'affiche au-dessus du pictogramme, le nom en texte revient si le logo manque ou ne charge pas (test `scelle_app_t`, 6 sabotages ; `tests/scelle_t.mjs`). Tuiles « Dernières extensions » de 1f retirées le même jour (doublon de la liste triée par date, choix de l'utilisateur). Publié en v-187.
- **1h. Noms français des produits** (demande de l'utilisateur du 16 déc.) — publiée en v-188 le 16 déc. : `sealedName` (`js/scelle.js`) traduit 41 formulations (ETB, Display, Bundle, Carton de…) avec le nom FR de l'extension, 859 des 1 817 produits reliés ; sinon nom anglais. Lot B possible plus tard : noms de Pokémon EN → FR via TCGdex (vérifié faisable : Umbreon → Noctali), pour les blisters et coffrets.
- **1i. Dessins des produits** (demande de l'utilisateur du 16 déc.) — prête en v-189 : `sealedVis` / `sealedArt` (`js/scelle.js`) choisissent un des 12 dessins `scelle-svg/` et posent logo ou bandeau d'extension et badge ; tuile, fiche, collection, wishlist. Sur 4 562 produits : coffret 976, booster 895, display 577, deck 575, blister 553, pokébox 401, mini-tin 153, carton 146, ETB 133, kit 81, bundle 60, UPC 12. À surveiller : mentions dessinées « ×10 ETB », « 36 / 6 / 3 BOOSTERS » sur certains dessins.
- **Critère de fin** : les 4 cartes donnent une variation cohérente avec la valeur affichée ; un test permanent par cause ; contrôle complet à 0 point.

## 2. Produits scellés

- **Objectif** : suivre les scellés dans l'app.
- **Brief** : `docs/briefs/scelle-pokemon-fr.md`. S'il n'est pas encore dans le dépôt, le demander à l'utilisateur avant de commencer.
- **Étape 0** (fait par Claude, sans action de l'utilisateur) : un script dans `tools/` récupère les fichiers publics de Cardmarket (sans compte), compte le scellé Pokémon et voit si le FR est séparé. Compte rendu dans le RETEX du brief, puis arrêt : l'utilisateur décide avant l'étape 1. Seul cas où l'utilisateur intervient : si la source n'est pas accessible depuis l'environnement de Claude Code.
- **Fait le 14 déc.** : étape 0 (`tools/scelle-etape0.mjs`, compte rendu dans le RETEX du brief) : source téléchargeable sans compte, 5 289 produits, **le FR n'est pas séparé** (prix toutes langues), CGU à lire par l'utilisateur (page anti-robots).
- **Étape 1 (accord du 14 déc., quatre adaptations, voir `docs/decisions.md`)**, en 4 morceaux d'une heure, dans l'ordre :
  - **1a. Données** — fait le 14 déc. : `tools/scelle-pk.mjs` écrit `data/scelle-pk.json` chaque nuit (tâche « Produits scellés »), 4 561 produits dont 1 817 reliés à 144 extensions FR ; test `tests/scelle_t.mjs` (11 cas, sabotages attrapés).
  - **1b. Ajouter** — fait le 15 déc., non publié (`js/scelle.js`, test `tests/scelle_app_t.py`, 11 sabotages attrapés) : sélecteur Cartes / Produits scellés (Pokémon), recherche FR et EN, filtres type / extension, tri par date, pictogrammes par type (`icons.js`), ajout rapide et Annuler ; nouveau type d'exemplaire `kind:'sealed'` validé à l'import et à la synchro (anciennes versions vérifiées, `MIN_VERSION` seulement avec accord) ; `sw.js` pour le fichier.
  - **1c. Collection, fiche simplifiée, Valeur (« dont scellé »), export (colonne « type »)**, pastille « i » toutes langues — fait le 15 déc., non publié (même test, partie `collection`).
  - **1d. Wishlist et alertes, hors ligne, données extrêmes (1 500 cartes + 200 scellés)**, 320 / 412 / 1366, Mode Safe, puis contrôle béton et accord avant `git push` — fait le 15 déc. (alerte depuis la fiche, serveur des notifications qui lit le fichier de la nuit, parties `alertes`, `extremes`, `combinaisons` du test).
- **1e. Langue de l'exemplaire** (demande de l'utilisateur du 15 déc., même écran et même code, critère de fin inchangé) — publiée en v-185 le 15 déc. : FR / EN / JA par exemplaire, même sélecteur que les cartes, choix dans l'ajout détaillé et Modifier, drapeau dans la fiche et la vignette ; prix toujours toutes langues (partie `ajouter`, `donnees`, `collection` du test, 7 sabotages).
- **1f. Fiche du produit comme une carte, écran Ajouter aligné** (demande de l'utilisateur du 15 déc.) — publiée en v-186 le 15 déc. : `openSealedPage` (`js/scelle.js`) remplace le petit formulaire et l'ancienne fiche ; Ajouter : filtres sur la ligne de recherche (PC), « Dernières extensions », tuiles carrées, note derrière le « i » (test `scelle_app_t`, 12 nouveaux sabotages).
- **Critère de fin** : celui de la section « Fin » du brief.

## 3. Formulaire « Ajouter un exemplaire » et « Modifier »

- **Objectif** : un formulaire sans listes déroulantes natives, cohérent avec la fiche (onglets « Cet exemplaire » / « Marché »).
- **Maquette validée le 9 déc.** : https://claude.ai/artifact/HozisELmttFNkLSwengWzd
- **Contenu** : Brute / Gradée en tête ; société et note en pastilles ; aperçu dans son boîtier ; achat sur une ligne ; valeur manuelle seulement pour une carte gradée ; alerte de prix déplacée dans « Marché » ; quantité en − / +.
- **Fichiers** : `addForm` (`js/fiche.js`), `extraFields` (`js/prix.js`).
- **Contraintes** : aucune donnée existante ne change de forme (import, synchro, export inchangés) ; Mode Safe ; textes FR et EN ; tests permanents.
- **Découpage (17 déc., voir `docs/decisions.md`)** : 3a puis 3b.
  - **3a. Formulaire** — fait le 17 déc., non publié : `copyForm` (`js/fiche.js`) sert à Ajouter et à Modifier : Brute / Gradée en tête, aperçu (carte seule avec son état, ou boîtier de la société), société, note 10 à 1 et sous-note en pastilles, certificat et valeur (gradée seulement ; gardée pour une brute qui en avait une), quantité − / +, achat sur une ligne, « + Ajouter une note » ; `readExtra` (`js/prix.js`) ignore la gradation d'une brute. Test `tests/formulaire_t.py` (11 sabotages attrapés), `gradation_t --only notes` adapté.
  - **3b. Alerte et finitions** — **publiée en v-190 le 17 déc.** (lot 3 terminé ; reste à l'utilisateur : essai sur téléphone avec une carte brute et une gradée) : alerte de prix retirée du formulaire (plus aucune liste déroulante) ; ligne « 🔔 Alerte de prix » dans « Marché » d'une carte possédée, enregistrée sur l'exemplaire du dessus, ou sur celui qui en a déjà une ; « Modifier » garde l'alerte de l'exemplaire ; Mode Safe (« Alerte active », aucun montant), 320 / 412 / 1366 (partie `alerte` et `ecrans` de `formulaire_t`, 16 sabotages attrapés ; bouton trop petit à 320 px trouvé par `boitier_t` et corrigé).
- **Critère de fin** : maquette reproduite ; Brute ↔ Gradée testé ; 320 et 412 px ; Mode Safe ; accord de l'utilisateur.

## 4. Correctifs eBay et logos (lot 1)

- **1a. Langue des ventes eBay** : une carte FR ramène des ventes EN. Filtre « Langue » dans l'adresse ; eBay.fr pour une carte FR, eBay.com pour une carte EN, quelle que soit la langue de l'interface ; 130point filtré aussi. Fichiers : `ebayUrl` (`js/interface.js`), `sold_alt` (`js/fiche.js`). Validation : 3 liens de cartes FR (dont une au nom identique en EN) ne montrent que des ventes FR, à confirmer par l'utilisateur.
- **1b. Tuiles d'Ajouter qui se décalent** : le logo est supprimé après un échec de chargement (`data-err="rmp"`). Garder la case du logo, avec un visuel d'attente. Fichier : `renderAddHome` (`js/scan.js`). Même correction pour Magic et One Piece si le défaut y est aussi.
- **1c. Annonces en cours sur une carte possédée** : lien secondaire « Annonces en cours ↗ » sous « Ventes conclues » (ligne `.sh-sold-alt`), textes FR et EN.
- **Critère de fin** : un test permanent par point ; aucune tuile ne bouge entre le premier affichage et la fin des chargements.

## 5. Test sur iPhone réel

- **Objectif** : mesurer le problème de caméra signalé par le rapport d'analyse, avant toute décision sur Capacitor.
- **Qui** : l'utilisateur fait le test. Claude ne code rien avant son retour. **Bloqué pour l'instant** : pas d'iPhone disponible, en recherche d'un testeur. Le fil peut passer aux lots 3 et 4 avant.
- **Critère de fin** : retour noté dans le RETEX du brief du scan.

## 6. Contrôle béton des v-162 à v-167

- **Objectif** : valider la gradation en deux temps.
- **Quand** : sur demande de l'utilisateur, avant de publier la gradation dans sa version finale.
- **Critère de fin** : rapport du contrôle béton à 0 alerte.

## 7. Gradation : deux modes

- **Objectif** : une mesure du centrage recto et verso au plus près de la note réelle, en deux entrées : « Vérifier pour la gradation » de la Collection (carte en main, guidage) et nouvelle section de la Wishlist (photos du vendeur, résultat « indicatif »). Le scan simple n'est pas touché.
- **Brief** : `docs/briefs/gradation-deux-modes.md` (à lire en entier, avec `gradation-centrage.md`). Il reprend et réordonne les étapes de `gradation-precision.md`.
- **Étapes** : dans l'ordre du § 7 du brief, une à la fois ; chaque étape doit baisser l'erreur du banc sans en faire monter une autre.
- **Étape 0** (13 déc.) : banc `python3 tests/gradation_t.py --only precision` fait, référence v-164 / v-167 notée dans le RETEX du brief. Seuils PSA / CGC / BGS tranchés (13 déc.). Reste : libellés CCC 8,5 à 1 (site CCC non joignable d'ici), profils de vrais téléphones.
- **Étape 1** (13 déc.) : guidage de la prise fait (`gcGuide`, test `--only camera`) ; non publié.
- **Étape 2** (13 déc.) : zone verte à 8° (`gcTilt`, test `--only zoneverte`), validée par l'utilisateur ; non publié.
- **Étape 3a** (13 déc.) : marge d'incertitude par face (`gcUncert`) et règle « toute la fourchette passe le seuil », enregistrée avec la mesure ; non publié.
- **Étape 3b** (13 déc.) : fourchette « ± 0,8 » affichée sur chaque face du résultat et dans les ratios en direct, explication FR / EN ; non publié.
- **Étape 4** (13 déc.) : photo lue jusqu'à 4000 px (`GC_MAXPX`) ; redressement à 24 px/mm essayé puis écarté (choix validé) ; non publié.
- **Étape 5** (13 déc.) : bord extérieur mesuré essayé : gain seulement avec distorsion, perte ailleurs ; non gardé tel quel (validé), repris dans l'étape 6 pour les seules photos aux bords courbés.
- **Étape 6** (13 déc.) : bords courbés détectés (`gcCurve`), fourchette élargie, bord extérieur mesuré dans ce cas seulement, conseil « recule un peu et zoome ×2 » ; non publié.
- **Étape 7** (13 déc.) : 2ᵉ photo, carte tournée d'un demi-tour, proposée seulement en « Limite » ; moyenne des deux mesures (marge resserrée d'environ 25 %), « Mesure instable » si elles ne concordent pas ; non publié.
- **Étape 10a** (14 déc.) : photos de vendeur recadrées serré mesurées en mode photo fournie (12 sur 12 au lieu de 6, erreur moyenne 0,42) ; non publié. 
- **Étape 11** (14 déc.) : CCC en mesure seule (mention « pas de seuil chiffré », aucune note, jamais « Candidate ») ; non publié. Libellés CCC 8,5 à 1 toujours à relever sur le site officiel.
- **Contrôle béton** (14 déc.) : toutes les suites (normal et processeur ×6), contrôle complet et GitHub à 0 ; auto-vérifications toutes attrapées. Corrigé : test du guidage caméra trop pressé en ×6, 8 sabotages périmés ou ambigus recalés, et l'outil refuse désormais un sabotage dont la cible manque ou existe en double. Sauvegarde `sauvegarde-2026-12-14`. **Publié en v-182 le 14 déc.**
- **Étape 10b** (14 déc.) : Wishlist → « Vérifier avec les photos du vendeur » : import, liste à demander au vendeur (copiable), résultat « Indicatif », jamais « Candidate » ; non publié.
- **Étape 9** (14 déc.) : sous-note de centrage d'une carte gradée, comparée à la prévision de l'app, écart moyen dès 3 cartes ; non publié. Jeu de validation en attente : cartes à bordure, photographiées dans l'app avant l'envoi.
- **Étape 8** (13 déc.) : blanchiment repéré au recto aussi (bordures jaune, noire, argentée, rouge) ; bordure claire ou absente → « non vérifiable », jamais « RAS » ; non publié.
- **Contraintes** : aucune photo gardée ni vidéo, rien d'envoyé ; CSP inchangée, aucun `on…=` ; textes FR et EN ; barèmes `GRADE_CENTER` changés seulement avec une source officielle datée.
- **Critère de fin** : celui du § 8 du brief (`--only precision` : ≤ 0,5 point sur photos nettes, ≤ 1 avec distorsion ; jamais « Candidate » quand la fourchette touche le seuil ; CCC sans pastille), contrôle béton complet, puis accord de l'utilisateur avant `git push` sur `main`.

## 9. Gradation : RETEX 2 (photos de vendeurs)

- **En pause depuis le 21 déc.** : lots B et C remplacés par les lots 10 à 12 (`docs/briefs/tri-gradation.md`). Ne pas les commencer ; à reprendre seulement si le lot 10 échoue.
- **Objectif** : mesurer correctement les photos d'annonces (scans, toploaders, présentoirs, cartes holo récentes à bordure argentée ou sombre), sans jamais bloquer ni afficher un vert trompeur.
- **Brief** : `docs/briefs/retex-2.md` (à lire en entier, avec `gradation-deux-modes.md`). Photos : `tests/photos/retex2/`.
- **Étapes** : étape 0 (labo de gradation, page de test à part), puis lot A (contour de la carte), puis lot B (bordures non jaunes), puis lot C (affichage) ; un lot à la fois, compte rendu à l'utilisateur entre chaque.
- **Étape 0** (20 déc.) : labo de gradation fait (`labo.html`, test `tests/labo_t.py`), **en ligne le 20 déc.** (https://aj2chart.github.io/pokefolio/labo.html) ; compte rendu et point de départ du lot A dans le RETEX du brief. Reste à l'utilisateur : donner les verdicts dans le labo et envoyer l'export.
- **Lot A** (20 déc.) coupé en A-1 (banc, A1, A3), A-2 (A2 + A6), A-3 (A4, A5). **A-1 fait** (non publié) : banc `tests/retex2_t.py`, captures d'écran recadrées (`gcBars`), côté sur l'ombre d'un scan corrigé (`gcSideFix`) ; compte rendu dans le RETEX du brief, deux alertes du banc tranchées (acceptées). **A-2 essayé, rien de gardé** (détail dans le RETEX) : banc de 20 photos en étui prêt (`tests/photos/retex2/etuis/`, références validées le 20 déc.). Remarque de l'utilisateur à traiter plus tard : dans le labo, la loupe de l'outil des coins « dégrade » la photo, ce qui gêne pour placer coins et traits précisément.
- **A-3 fait le 20 déc.** (non publié, branche `claude/trusting-dijkstra-modgtx`) : A4, plus d'impasse après un refus (coins à la main, « Continuer quand même » pour un étui, « Passer le recto », messages « demande au vendeur… ») et fin du faux « Carte trop petite » ; A5, mêmes chiffres dans les deux modes (captures d'écran traitées partout). Compte rendu dans le RETEX du brief.
- **A6, marge selon la qualité, fait le 21 déc.**, **publié en v-193 le 21 déc.** (contrôle complet à 0) : côté déduit des proportions et image trop petite élargissent la marge avec la raison affichée ; plus de + 1 point d'office pour « Continuer quand même » ; marge au-delà de ± 5 enfin gardée à l'enregistrement. Compte rendu dans le RETEX du brief. **Reflet sur une bordure fait le 21 déc.** (non publié) : ce côté seul incertain, un reflet ne fait plus perdre la bordure, verso du Noctali mesuré ; **A6 fini**. Restent pour le lot A : capture Mew et 151 (« étui » : « Continuer quand même » existe) ; **essayées le 21 déc., rien de gardé** (détail et piste dans le RETEX) : il faut d'abord quelques photos de ce type (carte argentée en toploader sur fond noir) avec leurs coins de référence.
- **Cas 7, carte plein cadre, fait le 21 déc.**, **publié en v-195 le 21 déc.** : Méga-Dracolosse qui remplit la photo, refusé « coupée » en v-194 ; mesuré sur les deux photos, contour à 0,68 % (original) et 0,85 % (capture) ; détail dans le RETEX du brief.
- **Critère de fin** : chaque photo donne le résultat attendu du tableau du brief ; même photo analysée 5 fois dans chaque mode → dans la marge ; jeux du RETEX 1 et `--only precision` sans régression ; contrôle béton, puis accord de l'utilisateur avant `git push` sur `main`.

## 10. Gradation : trouver la carte par son illustration (prototype)

- **Objectif** : dans le labo, trouver la carte par son image de référence, mesurer le centrage sur la photo, et comparer avec le moteur actuel.
- **Brief** : `docs/briefs/tri-gradation.md`, partie « Lot 10 » (essai du 21 déc., réglages, limites connues).
- **Fichiers** : `labo.html`, `labo/`, `tests/`. L'app ne change pas ; OpenCV dans le labo seulement.
- **Étapes** (une session chacune si besoin) : 10a trouver, 10b mesurer, 10c reconnaître la carte automatiquement, 10d comparer. **D'abord** vérifier que le navigateur peut lire les pixels des images officielles ; sinon s'arrêter et le dire.
- **10a fait le 21 déc.**, **labo en ligne le 22 déc.** : 36/36 photos trouvées, 0 mauvaise carte acceptée, coins justes 28/29 (ancien moteur 21/29) ; détail dans le RETEX du brief. Reste à l'utilisateur : choisir quoi faire pour One Piece (images illisibles par le navigateur). Temps sur son téléphone, mesuré le 22 déc. : 0,9 s.
- **10b fait le 22 déc.**, **labo en ligne le 22 déc.** : vrai bord en violet, orange renommé, centrage affiché ; 143 bords sur 144 tracés, le dernier annoncé « non visible » ; ≈ 1 point d'erreur sur des cartes à la découpe connue ; détail dans le RETEX du brief. Reste à l'utilisateur : vérifier le trait violet et le temps sur son téléphone.
- **10c fait le 22 déc.** (non publié) : bouton « Reconnaître la carte » dans le labo, rien à taper ; 33 photos sur 36 reconnues (scan actuel : environ 7), aucune mauvaise carte annoncée, recherche à la main en secours ; détail dans le RETEX du brief. Restent : accord de l'utilisateur pour mettre le labo en ligne, puis temps à mesurer sur son téléphone.
- **10d fait le 22 déc.** (non publié) : ancien et nouveau moteur comparés sur les 36 photos, références refaites à l'aveugle ; nouveau : coins justes 33/33 (ancien 21/33), centrage chiffré 68 fois sur 69 (ancien 10), écart médian 0,8 point ; détail dans le RETEX du brief. **Lot 10 validé par l'utilisateur le 22 déc.** Reste à l'utilisateur : mesurer le temps complet sur son téléphone (10b et 10c).
- **Critère de fin** : tableau ancien / nouveau moteur sur toutes les photos de `retex2/` et `etuis/` face aux seuils du brief, temps mesurable sur le téléphone de l'utilisateur, compte rendu dans le RETEX du brief.

## 11. Gradation : verdict et rentabilité

- **11a fait le 22 déc.**, **publié en v-196 le 22 déc.** (commencé avant la 10d au choix de l'utilisateur) : rentabilité sur la fiche d'une carte non gradée (prix et frais saisis, `rentOpen`), seuil du BGS Gold corrigé, notes spéciales « exclue / pas exclue » ; détail dans le RETEX du brief.
- **11b fait le 22 déc.**, **publié en v-197 le 22 déc.** : verdict Non / À vérifier / Ça se tente (À éviter / À creuser pour un vendeur) et points C1, C2, C3, B2, B3 du RETEX 2 ; détail dans le RETEX du brief. Reste à l'utilisateur : confirmer la règle BGS (une note finale 9,5 tolère une sous-note de centrage 9) ; lire le seuil PSA 10 au recto sur la page officielle (55/45, ou 55/45 à 60/40).
- **Objectif** : dire si payer une gradation peut valoir le coup (Non / À vérifier / Ça se tente) pour PSA, CCC, BGS et CGC, notes spéciales comprises, avec des prix saisis par l'utilisateur.
- **Brief** : `docs/briefs/tri-gradation.md`, partie « Lot 11 ».
- **Critère de fin** : verdict et calcul justes sur des cas connus (tests permanents), aucun « Ça se tente » avec le verso seul ou des photos de vendeur, seuil du BGS Gold corrigé, FR et EN.

## 12. Gradation et scan : nettoyage de l'ancien moteur

- **Ne pas commencer avant que le nouveau moteur soit dans l'app et confirmé sur le téléphone de l'utilisateur.**
- **Objectif** : supprimer les règles de détection devenues inutiles et réduire ce qui est téléchargé.
- **Brief** : `docs/briefs/tri-gradation.md`, partie « Lot 12 ».
- **Critère de fin** : aucune carte perdue sur les bancs, lignes et poids supprimés chiffrés, Contrôle béton.

## 14. Gradation : mettre le nouveau moteur dans l'app

- **14a faite le 23 déc.**, pas publiée (rien de visible ; publication prévue en 14d) : chiffres du banc identiques, détail dans le RETEX du brief.
- **14b faite le 23 déc.**, pas publiée (rien de visible) : marge ± calculée par le nouveau moteur, aucune des 68 mesures du banc hors de sa marge ; détail dans le RETEX du brief.
- **14c coupée en deux. 14c-1 faite le 23 déc.**, pas publiée : depuis une fiche Pokémon, la photo donne le centrage sans coins ni lignes, l'ancien parcours en secours. **14c-2 faite le 23 déc.**, pas publiée : même mesure avec les photos du vendeur (Wishlist), et le blanc imprimé de la carte n'est plus pris pour un reflet ; détail dans le RETEX du brief. **14d : v-198 publiée le 23 déc.** (contrôle complet à 0 point ; photo automatique du verso corrigée). **Reste à l'utilisateur** : essai sur son téléphone, 5 à 10 cartes dont le Psykokwak, 3 s par photo au plus ; le lot 14 se termine quand il le valide. **Essai du labo le 24 déc.** (détail dans le RETEX du brief) : 20 cartes sur 20, mais sur les photos du banc ; restent des cartes nouvelles, des versos et la caméra de l'app.
- **Préparé le 22 déc. à la demande de l'utilisateur.** À faire avant les lots 12 et 13. **Accord donné par l'utilisateur le 23 déc.** : OpenCV dans l'app, ≈ 4 Mo téléchargés une seule fois, à la première vérification.
- **Objectif** : depuis une fiche, trouver la carte par son illustration et mesurer son centrage sans placer coins ni lignes à la main, bordures argentées et étuis compris.
- **Brief** : `docs/briefs/moteur-dans-app.md` (à lire en entier), et le RETEX des lots 10a, 10b, 10d dans `docs/briefs/tri-gradation.md`.
- **Étapes** (une session chacune) : 14a le moteur dans l'app, sans rien changer à l'écran ; 14b la marge ± ; 14c le parcours ; 14d essai sur le téléphone puis publication.
- **14e faite le 25 déc., v-199 en ligne** : image du dos calée. **14f faite le 25 déc. (v-200)** : la photo automatique part aussi carte en main (l'app croyait que la carte bougeait) ; détail dans le RETEX du brief. **v-200 en ligne le 25 déc.**, mais 55 s d'attente chez l'utilisateur (contour non vu). **14g faite le 25 déc. (v-201)** : la caméra cherche la carte par son dessin. **Reste à l'utilisateur, une fois la v-201 en ligne** : photo automatique recto et verso, carte en main, et temps par photo (3 s au plus) ; le lot 14 se termine quand il le valide. Branche `photos-14e-dos` (photo de son verso) à supprimer par lui sur GitHub : refusé depuis une session.
- **14h, petite session** (26 déc.) : un bord juste est refusé quand la carte est très décentrée dans un étui ; diagnostic et critère de fin dans le RETEX du brief.
- **Critère de fin** : seuils du brief tenus sur les 36 photos du banc, ancien moteur en secours dans tous les cas prévus, essai validé par l'utilisateur, contrôle complet à 0 point.

## 15. Import groupé : reconnaître plusieurs cartes d'un coup

- **Préparé le 24 déc. à la demande de l'utilisateur**, après son essai du labo (20 photos importées ensemble, 20 cartes reconnues).
- **Objectif** : choisir plusieurs photos, vérifier la liste des cartes reconnues, tout ajouter à la Collection en un appui.
- **Brief** : `docs/briefs/import-groupe.md` (à lire en entier).
- **Étapes** (une session chacune) : 15a « Tout reconnaître » dans le labo (peut se faire tout de suite, sert aux essais du lot 14) ; 15b la reconnaissance dans l'app, rien de visible ; 15c l'écran d'import, maquette d'abord ; 15d essai puis publication.
- **15a-2, petite session, faisable tout de suite** : labo, images absentes de « Chercher à la main » pour 33 cartes de la 30ᵉ (Mew R/G/B, Collection Classique), et export plus précis quand une carte n'est pas reconnue. Détail dans le RETEX du brief, « Mew R/RGB ». Fin : les trois Mew et une Collection Classique s'affichent et se cherchent à la main, test permanent.
- **15a-3, petite session** (25 déc.) : reconnaître une carte couchée ou à l'envers sur la photo ; aujourd'hui seules les cartes droites sont cherchées. Diagnostic, piège de la réimpression et critère de fin dans le RETEX du brief, « Carte couchée ». Peut se faire avec la 15a-2 si la session le permet.
- **Ne pas commencer 15b avant** : lot 14 validé par l'utilisateur, et son accord pour utiliser OpenCV (≈ 4 Mo) hors de la gradation.
- **15a faite le 24 déc.**, **labo en ligne le 24 déc.** : « Tout reconnaître », arrêt et reprise, bilan, marge ± à côté de « Vrai bord » ; 20 photos sur 20, mêmes résultats que ligne par ligne ; détail dans le RETEX du brief. Reste à l'utilisateur : essai sur son téléphone, avec des cartes jamais photographiées si possible.
- **Critère de fin** : seuils du brief tenus, aucune carte ajoutée sans validation, « Annuler » défait tout le lot, essai validé par l'utilisateur, contrôle complet à 0 point.

## 13. Gradation : estimer les seuils de centrage de CCC

- **Plus tard, quand l'utilisateur aura des photos** (idée de l'utilisateur, 22 déc.). CCC ne publie aucun seuil : l'estimer en mesurant des cartes déjà notées.
- **Photos à fournir** : boîtiers CCC, recto et verso, de face, cartes à bordure visible, **sous-note de centrage** connue (la note globale ne suffit pas ; 10 Black = centrage 10). Surtout des centrages 9,5 et 9, et des 10 un peu décentrés.
- **Étapes** : 3 ou 4 cartes pour vérifier que le moteur du labo mesure à travers un boîtier CCC, puis 10 à 15 pour voir si une limite se dessine, puis environ 30 par sous-note.
- **Règles proposées** : « seuil estimé » écrit dans l'app, jamais « Non » sur une estimation ; dans le dépôt, seulement les mesures, pas les photos d'autres personnes.

## 16. Revue d'interface : à corriger d'abord

- **Objectif** : ne plus perdre une saisie en modifiant un exemplaire, et corriger trois défauts de la Collection (recherche sans résultat, pastille illisible en clair, vignettes inaccessibles au clavier).
- **Brief** : `docs/briefs/revue-ui-1.md` (à lire en entier ; la cause du premier point y est déjà vérifiée).
- **Fichiers probables** : `styles.css`, `js/fiche.js`, `js/collection.js`, `js/interface.js`, `js/scelle.js`, `i18n.js`.
- **Critère de fin** : les 4 points corrigés, un test permanent par point, contrôle complet à 0 point, accord de l'utilisateur.

## 17. Revue d'interface : améliorations et finitions

- **Après le lot 16.** Deux sessions : 17a (en-tête sur tablette, filtre Gradation sur une ligne, numéro de carte entier, boutons plus grands), puis 17b (icônes à la place des emojis, drapeaux à 320 px, wishlist vide).
- **Brief** : `docs/briefs/revue-ui-2.md`.
- **Critère de fin** : captures avant / après montrées à l'utilisateur, un test permanent par point, contrôle complet à 0 point, accord de l'utilisateur.

## 8. Plus tard (à cadrer un par un)

- **Détection de la carte sur une photo importée** dans la gradation. Piste : aligner `gcFind` (`js/gradation.js`) sur la détection de l'import du scan.
- **Sécurité des données** : vérifier que les scellés passent par la synchro sans casser les anciennes versions (`MIN_VERSION`), et que sauvegarde et restauration couvrent les nouveaux types.
- **Statistiques de portefeuille** : point de départ, l'onglet Valeur.
- **Import multi-formats**.
- **Frais et plateforme** dans l'historique d'achats et de ventes.
- **Capacitor** : à reprendre à la publication, après le test iOS.

**Idées** : (aucune pour l'instant)
