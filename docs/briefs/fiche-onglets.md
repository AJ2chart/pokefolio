# Gleamvault — brief « Nouvelle fiche d'une carte : paquet entier, vue d'ensemble, onglets »

Choisi par l'utilisateur le 8 déc. 2026 sur maquette (page Design https://claude.ai/artifact/MKL54moGfPJvwrECedjHhQ, artboard « Fiche — C »).
Pourquoi : la fiche (vérification pour la gradation, prix, eBay, graphique, « Mes exemplaires »…) « part dans tous les sens » pour un nouvel utilisateur.
Suite de `roue-pile-boucle.md` (paquet qui boucle v-176, carte ≈ 60 % de l'écran v-177). Code : `js/fiche.js`, `openSheet` > `draw`.

## 1. Haut de fiche (étape 1)
- Nom de la carte + drapeau en haut à gauche, bouton fermer ✕ à droite, sur la même ligne (le nom passe à la ligne s'il est long, jamais sous le ✕).
- Dessous, une ligne simple « série · numéro · ★ rareté » (les puces ♻ réimpression et ✎ carte manuelle restent, au bout de la ligne).
- Puis « 4 exemplaires · 3 283 € au total », **seulement si on possède la carte** (quantités comptées ; total masqué si « prix cachés »).

## 2. Le paquet, entier (étape 1)
- Juste sous le haut de fiche. Hauteur réservée pour qu'une carte gradée (boîtier) soit **entière, ombre comprise** : dans les maquettes A et B,
  le bas était rogné et l'utilisateur l'a remarqué. Les cartes de derrière (décalées vers le bas) comptent aussi.
- Rangée ‹ points · « PSA 10 · 1 / 4 » › sous le paquet (déjà là). À l'étape 2, le compteur devient un **bouton** « PSA 10 · 1 / 4 ⊞ » qui ouvre
  la vue d'ensemble, et la phrase « Maintiens le paquet pour tout voir et ranger » remplace « Maintiens un exemplaire pour le déplacer »
  (pas avant : un bouton sans effet tromperait, et la liste se range encore au maintien d'une ligne à l'étape 1).
- Un seul exemplaire non gradé : image seule, sans rangée ni phrase (inchangé).

## 3. Vue d'ensemble (étape 2) — remplace la liste « Mes exemplaires »
- S'ouvre par un **appui long ≈ 0,4 s sur le paquet** (bouger de plus de 8 px avant = glissé normal du paquet) ou en touchant le bouton compteur.
- Fenêtre « Mes exemplaires (4) · 3 283 € au total », bouton **OK** ; grille de **3 colonnes** : vignette (boîtier pour les gradés), note ou état, valeur.
- **Glisser une carte pour la ranger** (champ `ord` existant : enregistré, synchronisé, vignette de la Collection = dessus du paquet) ;
  **la toucher pour l'afficher** sur le paquet ; OK (ou Échap, ou ✕) pour revenir. L'exemplaire affiché est **entouré de jaune**.
- Clavier : flèches pour se déplacer dans la grille, Entrée pour afficher, **Alt + ↑ ↓** (et ← →) pour ranger.
- Doit passer **au-dessus du paquet** (bug vu sur maquette) : `isolation:isolate` sur la pile (déjà là) et z-index de la vue au-dessus de la fiche.
- Menu d'appui long du navigateur bloqué sur le paquet ; `preventDefault` du `touchmove` seulement une fois la carte soulevée dans la grille.

## 4. Onglets (étape 3)
- Deux onglets sous le paquet : **« Cet exemplaire »** et **« Marché »** (vrais onglets accessibles : `role="tablist"`, flèches ← →).
- « Cet exemplaire » (l'exemplaire du dessus du paquet) : état ou note, acheté le, valeur / payé / gain, gradation ou bouton
  « Vérifier pour la gradation », bouton **Modifier** (ouvre l'éditeur actuel dans l'onglet) ; le bouton supprimer passe dans l'éditeur.
- « Marché » : prix estimé, variation, graphique d'historique, ventes eBay, « Plus de détails » (mon prix, liens…).
- **Carte non possédée** : pas d'onglet « Cet exemplaire », directement le marché.
- Tout tient sur un écran, sans longue descente (référence : 412 × 780, hauteur réelle d'un téléphone). Barre du bas inchangée (♡ + « Ajouter un exemplaire »).

### Choix de Claude, à valider par l'utilisateur
- Le bloc wishlist (♥ dans la wishlist, prioritaire, alerte de prix) va dans l'onglet « Marché ».
- L'illustrateur passe dans « Plus de détails » du Marché.
- Le formulaire « Ajouter un exemplaire » s'ouvre sous les onglets (comme aujourd'hui sous la liste). Étape 3 : les onglets restent affichés pendant
  la saisie (le formulaire n'a pas de bouton Annuler : masquer les onglets laissait sans retour possible).
- Petit écran (320 px ou très bas) : la carte se réduit pour que les onglets restent visibles ; jamais rognée.
- Une ligne d'exemplaire ×3 (quantité) compte pour 3 dans « 4 exemplaires » mais reste **une** carte du paquet et de la grille (badge ×3).

## Tests (écrits avant le code, dans `tests/`)
- Étape 1 : `tests/boitier_t.py --only roue` complété (ou nouvelle partie `haut`) : nom + drapeau à gauche et ✕ à droite sur la même ligne,
  ligne série · numéro · rareté, ligne « N exemplaires · total » seulement si possédée, boîtier et ombre entiers dans la zone du paquet
  (bas de l'ombre ≤ haut de la rangée ‹ ›, rien rogné par un `overflow`), à 320 / 412 × 780 / 1366, roue de 12, « Collect Aura 10 ».
- Étape 2 : partie `ensemble` : ouverture à l'appui long et au bouton, appui court / glissé du paquet sans effet, grille 3 colonnes, au-dessus
  du paquet (point touché = la vue, `elementFromPoint`), contour jaune sur l'affiché, toucher = affiche, glisser = range (ordre gardé après
  rechargement et synchronisé), clavier Alt, OK / Échap. La partie `ordre` actuelle (lignes de la liste) est remplacée.
- Étape 3 : partie `onglets` : deux onglets si possédée, un seul (Marché) sinon, contenu de chaque onglet, Modifier dans l'onglet,
  onglets visibles sans défiler à 412 × 780, clavier ← →, champ jamais recouvert par le clavier du téléphone (éditeur), thèmes × langues × Mode Safe.
- À chaque étape : `node --check`, `controle_beton.py --quick`, puis le workflow « Contrôle complet » avant de demander l'accord de publier.

## Hors du dépôt public
- `comparaison-fiche-B-C.png` (racine de la branche `claude/serene-knuth-jhmao1`) est une image de travail : ne jamais la publier sur `main`.

## RETEX
_Retours à noter ici._
- Étape 1 (v-178) : tests `--only haut` écrits avant le code (en échec sur v-177 : nom sous le paquet). Le haut de fiche (`.sh-head`) passe avant
  le paquet et couvre les 2 colonnes sur ordinateur ; l'illustrateur reste en tête de la colonne de droite jusqu'à l'étape 3.
  - Piège de test : la fausse source TCGdex remplace le nom, la série et la rareté de l'exemplaire enregistré (« Carte 30 », « Rare ») ;
    pour un nom très long, identifiant de carte inconnu (`zz99-<nom>`). Total comparé espaces fines normalisées (`fmtEur` → `\s`).
  - Sur ordinateur, la fiche est centrée : positions du nom et du ✕ mesurées par rapport à la fenêtre, pas à l'écran.
- Étape 2 (v-179) : tests `--only ensemble` écrits avant le code (remplacent `ordre`). La liste « Mes exemplaires » laisse la place à **l'exemplaire
  affiché seul** sous le paquet (`.sh-cur`, redessiné quand le paquet tourne) : sans lui, plus de bouton modifier / retirer jusqu'à l'étape 3.
  - Vue d'ensemble = calque `position:fixed` dans la fiche, `z-index:60` + `isolation:isolate` ; test « au-dessus » par `elementFromPoint` au centre et en bas du paquet.
  - Rangement dans la grille : la carte visée prend la place dans le DOM pendant le glissé (les autres s'écartent), enregistrement au lâcher par `moveCopy`.
    Au doigt, si la grille défile (beaucoup d'exemplaires), 0,25 s de maintien avant de soulever, pour garder le défilement.
  - Échap : l'écouteur de la vue arrête la propagation, sinon le Échap global (`interface.js`) fermait toute la fiche.
  - Non testable ici : appui long et vibration au doigt sur un vrai téléphone (la souris de test simule le geste).
- Étape 3 (v-180) : tests `--only onglets` écrits avant le code ; l'audit `ecrans` passe aussi sur l'onglet Marché. Onglets = vrais `role=tab` / `tabpanel`
  (← → Début Fin, un seul onglet atteignable par Tab), bascule sans redessiner (attribut `hidden`), onglet gardé dans `st.tab` à chaque redessin.
  - « Cet exemplaire » (`copyRow`) : état ou note, version, ×N, « Acheté le », cases Valeur / Payé / Gain (`.money` sur la case entière pour le Mode Safe),
    vérification pour la gradation de **cet** exemplaire (`gcTopBlock([c])`), Modifier avec son libellé. Le bloc de gradation pour tous en haut de fiche disparaît.
  - Illustrateur dans « Plus de détails » (ex-« Détail des prix »), aussi en Mode Safe et sans prix.
  - Piège : `gradation_t` sabotait la ligne `${gcTopBlock(cs)}` du haut de fiche → sabotage déplacé sur l'appel de l'onglet.
  - Fiche plus courte sur ordinateur : l'ombre d'une carte seule passait sous la barre du bas (vu par `--only haut` à 1366 × 800) → place réservée sous le paquet.
  - `monprix_t` et `controle_beton.py` cherchaient le prix dans la fiche ouverte : ils ouvrent d'abord l'onglet « Marché » ; le contrôle vérifie aussi la fiche onglet Marché ouvert.
- v-181 (retour de l'utilisateur, 9 déc.) : léger décalage quand le paquet tourne avec « Cet exemplaire » ouvert (gradé : pas de bloc de gradation,
  124 px ; non gradé : 289 px), rien avec « Marché ». L'onglet prend la hauteur du plus grand exemplaire (`fixCopyH`, mesure cachée de chaque `copyRow`).
  - Piège : `display:flow-root` sur le panneau l'emportait sur l'attribut `hidden` (onglet caché de nouveau visible) → `.sh-tabp[hidden]{display:none}` ;
    le test lisait l'attribut, il regarde maintenant l'affichage réel (`checkVisibility`). Règle utile au Contrôle béton : un élément caché par `hidden`
    se vérifie par son affichage, jamais par l'attribut seul.
  - Précision de l'utilisateur : c'est la **page** qui bougeait un peu de haut en bas sous le doigt avec « Cet exemplaire », sur toutes les cartes,
    pas avec « Marché » : l'onglet était plus haut (262 à 301 px contre 245, bloc de gradation avec 3 lignes d'explication), donc la fiche dépassait
    juste l'écran. Explication raccourcie à une ligne (« Centrage, bords et coins avant l'envoi. »), bloc et cases resserrés : test « pas plus haut
    que Marché » à 412 / 360 (FR, EN) / 320 px. Règle : quand deux onglets se partagent l'écran, le plus court ne doit pas être celui qui rallonge la page.
