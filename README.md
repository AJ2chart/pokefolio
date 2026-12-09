# Gleamvault

Suivi de collection de cartes à collectionner (Pokémon, Magic: The Gathering, One Piece), installable sur PC et téléphone.

**App :** https://aj2chart.github.io/pokefolio/

- Bases de cartes françaises et anglaises séparées (API [TCGdex](https://tcgdex.dev)), extensions récentes incluses
- Prix Cardmarket et TCGplayer mis à jour chaque jour, fourchette de prix, liens vers les ventes réussies eBay ; date des prix sous la valeur (« Prix du jour · 9 h 12 », en orange au-delà de 48 h : un toucher actualise)
- Valeur : graphique jour après jour (message tant qu'il a moins de 3 jours, « depuis le … » quand la période dépasse l'historique), pastilles « i » qui expliquent le calcul de la valeur et du coût d'achat
- Scan d'une carte en mode document : caméra en direct avec le contour de la carte, photo prise seule quand la carte est immobile (option dans Réglages), carte redressée (aussi dans une pochette noire ou un étui), coins à placer à la main si besoin (fenêtre agrandie : cadre entier à glisser, zoom), lecture du nom et du numéro dans le navigateur (gratuite), nouvel essai avec la carte retournée ; reflet bloquant seulement sur le nom ou le numéro ; import d'une photo possible ; conseils en images après un scan raté et une fois avant le premier scan ; raisons d'un scan raté notées dans le journal d'erreurs
- « Vérifier pour la gradation » (bouton en haut de la fiche, proposée après un scan, filtre « Gradation » dans Collection) : photo par la caméra guidée du scan ou depuis la galerie, les 4 coins puis les 4 lignes du cadre intérieur, centrage recto et verso, bords et coins ; carte en étui ou trop près du bord de la photo : aucune mesure, mais la consigne (« Mesure incertaine, sors la carte de son étui », « Recule un peu »)
- Cartes gradées (PSA, CGC, BGS, CCC, PCA, Collect Aura) : boîtier coloré par société dans la fiche, étoile dorée sur la vignette ; alertes de prix, wishlist, historique
- Collection : une seule vignette par carte (exemplaires regroupés, prix additionnés)
- Fiche d'une carte : nom, série · numéro · rareté et total en haut ; paquet des exemplaires qui boucle (glisser, flèches, clavier) ; vue d'ensemble en grille (appui long ou bouton compteur) pour choisir et ranger ses exemplaires ; onglets « Cet exemplaire » (état ou note, achat, valeur, gain, gradation, Modifier) et « Marché » (prix, eBay, plus de détails, wishlist)
- Partage de la wishlist : image à envoyer ou lien vers une page publique en lecture seule
- Scan : lecture du numéro et reconnaissance par l'image (empreintes calculées chaque nuit par GitHub Actions, `tools/`, `hashes/`)
- Présentation guidée au premier lancement et écran « Quoi de neuf ? » après les grosses mises à jour
- Plusieurs jeux : Pokémon (TCGdex), Magic: The Gathering (Scryfall) et One Piece (OPTCG API, édition anglaise, prix TCGplayer convertis en euros au taux BCE du jour) ; choix du jeu dans Ajouter ; avec plusieurs jeux, boutons « Tous / Pokémon / Magic » qui filtrent Collection, Wishlist et Valeur
- Compte gratuit pour synchroniser sa collection entre appareils (Supabase), ou usage sans compte sur un seul appareil ; lien « mot de passe oublié » et « Changer le mot de passe »
- Ajouter : recherche par nom, extension (début de mot) ou numéro, tirer vers le bas pour actualiser

## Structure
- `index.html` : la page ; `styles.css` : les styles ; `i18n.js` : les textes FR/EN (une clé par ligne) ; `icons.js` : les dessins SVG ; `js/` : le code de l'application, en 13 fichiers chargés dans l'ordre (état et stockage, prix, affichage, compte, collection, recherche, One Piece, géométrie de la carte partagée par le scan et la gradation, scan, vérification pour la gradation, fiche carte, vues, démarrage) ; `boot.js` : démarrage (police, écran d'accueil)
- `sw.js`, `manifest.webmanifest`, `icons/` : app installable (PWA)
- `supabase/schema.sql` : table et règles d'accès des comptes
- `supabase/share.sql` : wishlists partagées par lien (lecture par jeton uniquement)
- `supabase/delete_account.sql` : suppression de son compte depuis l'app
- `supabase/push.sql` : notifications de prix (appareils abonnés) et historique des prix
- `supabase/functions/notify-prices/` : fonction serveur des notifications ; éditer `src/`, puis `node tools/build-push.mjs` génère `index.ts`
- `tests/` : tests automatiques (Chrome sans écran, sans internet : les sources sont simulées). `bash tests/tout.sh` = toutes les suites d'un coup (≈ 30 min ; ≈ 3 h avec `--slow --selftest`) ; `python3 tests/controle_beton.py` = contrôle complet, ≈ 6 min sur 4 navigateurs en parallèle (5 onglets, fiches et panneaux × petit téléphone / téléphone / PC × sombre / clair × FR / EN × Mode Safe, données extrêmes, appareil ralenti ×6) ; `--selftest` vérifie que chaque détecteur attrape un vrai bug réintroduit ; `node tests/push_t.mjs` = notifications de prix (serveur) ; `python3 tests/v150_t.py [--slow]` = non-régression v-150 ; suites ciblées `a11y_t`, `pentest_t`, `coll_t`, `scanfail_t`, `auth_t`, `gains_t` (date des prix, graphique, pastilles « i », aide du scan, données extrêmes), `gradation_t` (centrage mesuré, étuis, photo au bord, coins puis lignes), `boitier_t` (boîtier des gradées, paquet qui boucle, haut de fiche, vue d'ensemble, onglets), `monprix_t` (mon prix calé sur le marché), `recherche_t`, `liens_t` (liens eBay des réimpressions), `tirer_t` (tirer pour actualiser), `scan_document_t` (scan en mode document : photos fabriquées, fausse caméra, coins, étuis et pochettes, photo seule, essai retourné, fenêtre des coins, reflets, journal du scan), `i18n_t`, `css_t`, `sw_t`, `version_t`, `decoupage_t` (découpage de l'ancien `app.js` : aucune ligne perdue ni doublée, démarrage sans erreur), et `rendu_t --ref <dossier>` (rien n'a changé à l'écran par rapport à une version de référence) ; mesure du taux de reconnaissance du scan : `python3 tests/reco_mesure.py [--root <dossier>]` (240 photos fabriquées, vrai lecteur de texte)
- `tools/` : nouvelle version partout (`bump.mjs`), empreintes des cartes pour le scan (`hash-cards.mjs`, `phash.mjs`) et des bibliothèques (`sri.mjs`) ; `.github/workflows/` : tâches automatiques (empreintes des cartes, empreintes des bibliothèques `sri.yml`, maintien de Supabase éveillé, « Contrôle complet » `controle-beton.yml` à chaque envoi sur une branche de session ; détail des suites : `docs/tests.md`)

Les images et noms des cartes sont © The Pokémon Company / Nintendo / Creatures / GAME FREAK. Projet de fan non officiel, non affilié.
