# Gleamvault — carte du code

À lire seulement si le chantier touche ces fichiers. Déplacé de `CLAUDE.md` le 7 déc. 2026 (chantier « allègement »), sans rien changer.

## Les fichiers
- `index.html` : la page seule (ni script ni bloc `<style>` : la politique de sécurité CSP interdit tout script en ligne ; jamais d'attribut `on…=`, utiliser `data-err` / `data-act` ou `addEventListener`).
- `styles.css` : tous les styles, chargés dans le `<head>` avant `boot.js` (la page n'est jamais affichée sans style).
- `i18n.js` : tous les textes FR/EN (objet `I18N`), chargé avant `js/`.
- `icons.js` : les dessins SVG (drapeaux, onglets, icônes des Réglages, mot de passe, roue des bonnes affaires, logo de partage), chargé avant `js/`.
- `js/*.js` : l'application, en 13 fichiers (voir « Carte du code »), ex-`app.js` découpé le 1er déc. 2026 sans rien réécrire (+ `js/gradation.js` le même jour, `js/cardgeom.js` le 2 déc.). `boot.js` : démarrage (police, écran de lancement). `sw.js` : service worker (cache `gleamvault-vNN`, à incrémenter si `sw.js`, les icônes, le manifeste ou la liste des fichiers changent ; il garde les fichiers versionnés `?v=` de la page, `.js` et `.css`).
- `supabase/*.sql` : tables et règles d'accès (lancées à la main par l'utilisateur dans Supabase). `supabase/functions/notify-prices/` : éditer `src/`, puis `node tools/build-push.mjs` génère `index.ts` (à coller dans Supabase par l'utilisateur).

Lignes de plus de ~200 caractères tolérées (règle d'écriture de `CLAUDE.md`) : Restent plus longues : des textes de `i18n.js`, quelques règles de `styles.css`, deux tracés de `icons.js`, et ≈ 250 lignes anciennes de `js/` (toutes sous 500).

`tools/bump.mjs` (publier une version, voir `CLAUDE.md`) change le numéro partout dans `index.html` (meta `app-version`, commentaire `APP_VERSION = '…'`, `?v=` de `styles.css`, `boot.js`, `i18n.js`, `icons.js` et de chaque `js/*.js`).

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
| Scan en mode document : caméra en direct (`scanLive`, contour sur un aperçu de `SCAN_PREVIEW` px, conseils, photo automatique `settings.autoScan` ; option `host` : affichée dans une fenêtre déjà ouverte, utilisée par la gradation ; option `guide` : conseil de placement, photo automatique retenue tant qu'il s'affiche, gradation seulement), journal du scan (`scanReason`, `scanSessEnd` : codes de raison et résumé, source `scan` du journal d'erreurs), reflet sur une zone lue (`scanGlareZone`), déroulé commun aux 3 jeux (`scanStart` → coins → `scanGo` : redressement, qualité, lecture des zones `SCAN_ZONES`, nouvel essai retourné), Tesseract, reconnaissance par l'image (`recognize`, `PHASH_URL`), icônes `XICON` / `BELL` | `js/scan.js` |
| « Vérifier pour la gradation » : barèmes officiels datés (`GRADE_CENTER`), guidage de la caméra (`gcGuide`, `GC_GUIDE` : centrer → incliner moins → reculer / approcher ; inclinaison en degrés `gcTilt`, champ supposé `GC_FOV`, zone verte `GC_GUIDE.tilt`), bords courbés par l'objectif (`gcCurve`, `GC_DIST`, `gcDistort` : fourchette élargie, bord extérieur mesuré `gcOuterSide`, conseil `gc_dist`), photo lue jusqu'à `GC_MAXPX` = 4000 px (caméra guidée et import ; le scan garde sa limite), marge d'incertitude par face (`gcUncert`, `GC_UF`, enregistrée en dixièmes `u`, lue par `gcU`, défaut `GC_U` ; `gcFaceState` : « compatible » seulement si toute la fourchette passe le seuil), par face : temps 1 = coins proposés (`gcFind` : étui → « Mesure incertaine », contour au bord de la photo → « Recule un peu » ou étui (`gcInner`), rien trouvé → rectangle par défaut) puis l'outil des coins du scan (`cgCornerEditor`, tel quel), alerte de biais (`gcSkew`, face marquée `sk`) ; temps 2 = redressement et contrôle (`gcMeasure` : flou, reflets), 4 lignes du cadre intérieur à ajuster, ratios en direct colorés ; résultat, blanchiment, pastille (`gcBadge`, `gcSt`), statut (`gcStatus`) ; bouton en haut de la fiche (`gcTopBlock`), proposition après un scan (`gcAskAfterScan`, réglage `settings.gcAsk`, `scanPickAt` dans `scan.js`), filtre de la Collection (`gcFilterRow`, dans `collection.js`) ; champ `gc` de l'exemplaire (validé par `cleanGc` dans `etat.js`) ; aucune photo gardée | `js/gradation.js` |
| Fiche carte (`openEntry`, `openCard`), paquet des exemplaires qui boucle (`hero`, `bindPile` : glissé maison avec élan, exemplaire gradé dans son boîtier `.slab-f`, flèches et clavier), haut de fiche (`.sh-head`), onglets « Cet exemplaire » (`copyRow` dans `#shPanC.sh-cur`, `curCopy`, `bindRow`) / « Marché » (`priceHero` et wishlist dans `#shPanM`, `st.tab`), vue d'ensemble pour choisir et ranger (`ensView`, `bindEns`, `openEns` : appui long sur le paquet ou bouton compteur, glisser, Alt + flèches ; `moveCopy` → champ `ord`, validé dans `cleanEntry`, ordre `pileCmp` dans `etat.js`), historique des prix | `js/fiche.js` |
| Vues Wishlist, Valeur (`viewEvo`), Réglages (`viewData`) | `js/vues.js` |
| Démarrage (doit rester **le dernier** : il lance tout), visite guidée, cartes manuelles, mises à jour (`checkUpdate`, `applyUpdate`), garde de mise en page | `js/demarrage.js` |
Ordre de chargement : une instruction exécutée au chargement ne peut utiliser qu'une fonction d'un fichier **précédent ou du même fichier** (`tests/decoupage_t.py` vérifie le démarrage, aussi quand les fichiers arrivent lentement).

