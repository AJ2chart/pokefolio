# Gleamvault — brief « Produits scellés : Pokémon FR »

Validé par l'utilisateur le 7 déc. 2026. Pokémon d'abord, **en français seulement** pour l'instant (d'autres langues et jeux viendront peut-être plus tard). **Rien de payant.** Gros chantier : il se fait **en deux temps**. L'étape 0 se termine par un compte rendu, et l'utilisateur doit donner son accord avant l'étape 1.

## Étape 0 — Vérifier la source (sans toucher à l'app)
Source retenue : les **fichiers publics de Cardmarket**, ouverts à tous les utilisateurs du site, qui comprennent le scellé depuis l'ajout des « non-singles » : « Product List » (catalogue) et « Price Guide » (prix de tendance). Pages : `cardmarket.com/<langue>/<Jeu>/Data/Product-List` et `.../Data/Price-Guide`.
À faire, avec un script dans `tools/` (rien dans l'app) :
1. Trouver l'adresse stable des fichiers Pokémon (catalogue des non-singles + guide des prix) et vérifier qu'on peut les télécharger **sans compte**.
2. Compter les produits scellés Pokémon et relever les types de produits (booster, display, ETB, coffret, tin, blister, deck…) et les champs disponibles (nom, extension, date de sortie, catégorie).
3. **Point clé : la langue.** Le scellé FR est-il un produit à part, ou le même produit que l'EN avec un prix qui mélange les langues ? Relever 5 exemples (display, ETB, coffret, d'une extension récente et d'une ancienne).
4. Relire les conditions d'utilisation de ces fichiers (CGU de Cardmarket) et noter ce qu'elles disent.
5. Taille des fichiers bruts et du fichier réduit au scellé Pokémon.
**Compte rendu à l'utilisateur, puis arrêt** : chiffres, réponse sur la langue, conditions d'utilisation, et recommandation (continuer tel quel, ou adapter si le FR n'est pas séparé).

## Étape 1 — Intégration (après accord)
### Données
- Une **tâche GitHub Actions** chaque nuit (gratuite, dépôt public) lance le script de l'étape 0. Il garde le scellé Pokémon (FR si la source le permet), et écrit `data/scelle-pk.json` : id Cardmarket, nom, extension (reliée à l'id d'extension de l'index des cartes quand c'est possible), type de produit, date de sortie, prix de tendance, date du prix. Le fichier est commité **seulement s'il a changé**, et reste gardé tel quel si la source est en panne (on ne publie jamais un fichier vide ou cassé : contrôle de taille et de format avant le commit).
- L'app lit ce fichier comme l'index des cartes (cache, hors ligne), et **seulement** à la première ouverture de « Produits scellés ». Rien n'est appelé chez Cardmarket depuis le téléphone.
- Service worker : traiter `data/scelle-pk.json` comme l'index (incrémenter le cache si nécessaire).
### Interface
- **Ajouter** : sélecteur « Cartes / Produits scellés » (Pokémon seulement pour l'instant ; caché pour les autres jeux). Recherche par nom ou extension, avec la même règle que la recherche corrigée dans `ameliorations-7-dec.md` (mots de l'extension au début du mot) ; filtres par type de produit et par extension ; tri par date de sortie.
- **Images** : pas d'image dans la source. Un **pictogramme SVG par type** (dans `icons.js`) avec le nom de l'extension.
- **Ajout** : produit + quantité + prix d'achat + date (facultatifs), sans état ni gradation ni variante. Ajout rapide et « Annuler » comme pour les cartes.
- **Collection** : filtre « Tout / Cartes / Scellé ». Vignette avec le pictogramme. Fiche simplifiée : prix de tendance et sa date, prix d'achat, plus-value, lien Cardmarket du produit, historique des prix (même mécanisme que les cartes).
- **Valeur** : le scellé compte dans le total, avec un détail « dont scellé ». « Prix mis à jour le… » s'applique aussi.
- **Wishlist** et alertes de prix : possibles pour un produit scellé.
- Si la source ne sépare pas le FR : une pastille « i » explique que le prix vient de Cardmarket, toutes langues confondues.
### Données des utilisateurs
- Nouveau type d'exemplaire (ex. `kind:'sealed'`), validé à l'import et à la synchro (sauvegarde piégée, champs inconnus rejetés). Les anciennes versions de l'app ne doivent pas casser en recevant ces exemplaires par la synchro : vérifier, sinon monter `MIN_VERSION` **avec l'accord de l'utilisateur**.
- Export tableur : colonne « type » (carte / scellé).

## Tests (dans `tests/`)
- Script de l'étape 1 : fichier source fabriqué (normal, vide, cassé, énorme) → sortie correcte ou fichier précédent gardé.
- Recherche, filtres, tri, ajout rapide / Annuler, fiche, Valeur avec et sans scellé, wishlist, alerte.
- Synchro et sauvegarde avec des exemplaires scellés (dont piégés) ; ancienne version de l'app face à ces données.
- Hors ligne après une première ouverture ; première ouverture hors ligne → message clair.
- Données extrêmes : 1 500 cartes + 200 produits scellés, nom de produit très long, ×999.
- 320 / 412 / 1366, sombre / clair, FR / EN, Mode Safe (prix masqués), téléphone ralenti.

## Fin
Contrôle complet, captures, puis **accord de l'utilisateur** avant `git push` sur `main`. Gros chantier : **Contrôle béton** à la fin.

## RETEX
### Compte rendu de l'étape 0 (14 déc. 2026)
Script : `node tools/scelle-etape0.mjs [dossier]` (rapport à l'écran, rien d'écrit dans l'app ; dossier facultatif = fichiers déjà téléchargés).
- **Source** : `https://downloads.s3.cardmarket.com/productCatalog/productList/products_nonsingles_6.json` (catalogue) et `.../priceGuide/price_guide_6.json` (prix ; 6 = Pokémon). Téléchargés **sans compte** (hébergés sur Amazon, pas derrière la protection anti-robots du site). Mise à jour : catalogue du 14 déc., prix du 12 déc. (pas forcément chaque jour). Le réseau de Claude Code a dû autoriser `downloads.s3.cardmarket.com` et `www.cardmarket.com` (accord de l'utilisateur).
- **Chiffres** : 5 289 produits non-singles, dont 4 511 avec un prix de tendance ; 704 extensions. Types : coffrets (Box Set) 1 139, boosters 847, pièces (Coins) 700, displays 648, tins 582, blisters 563, decks à thème 561, ETB 174, PCG Set 34, lots 28, kits du dresseur 13.
- **Champs** : id, nom, type (id et nom), id d'extension, `idMetacard`, date d'ajout sur Cardmarket. Prix : moyenne, plus bas, tendance, moyennes 1 / 7 / 30 jours. **Manquent** : le nom de l'extension (seulement son id), la vraie date de sortie (la date d'ajout vaut 2007-01-01 pour tous les anciens produits), les images. Noms **en anglais seulement**.
- **Langue : le FR n'est pas séparé.** Un produit = toutes langues ; la langue est un choix de l'offre du vendeur, donc la tendance mélange FR, EN, DE, IT… Exemples : « Ascended Heroes Elite Trainer Box » (111,31 €), « Surging Sparks Booster Box » (241,25 €), « Prismatic Evolutions Surprise Box » (56,55 €), « Evolving Skies Booster Box » (2 026,86 €), « Base Set Booster Box » (19 020,98 €). Seuls quelques produits sont propres à une langue dans leur nom : 2 FR (boosters McDonald's 2018 et 2019), 30 JP, 38 chinois, 2 coréens, 29 ID/TH. Les displays européens à 18 boosters sont des produits à part (ex. « Mega Evolution Booster Box (18 Boosters) », 90,74 €).
- **Taille** : fichiers bruts 966 Ko (catalogue) + 15,7 Mo (prix, cartes comprises) ; fichier réduit au scellé Pokémon 384 Ko (87 Ko compressé pour le transfert).
- **Conditions d'utilisation : non lues.** Les pages de `www.cardmarket.com` (fichiers et CGU) renvoient la page anti-robots (Cloudflare) : à lire par l'utilisateur, en particulier sur la réutilisation et l'affichage des prix dans une autre app.
- **Recommandation** : continuer avec cette source, en adaptant : (1) pastille « i » « prix Cardmarket, toutes langues confondues » ; (2) noms des produits en anglais, donc nom FR de l'extension à relier (piste : les cartes de l'extension, que le fichier des singles relie au même id, à vérifier à l'étape 1), sinon recherche en anglais seulement ; (3) tri par date d'ajout plutôt que par date de sortie, ou date de sortie reprise de l'extension reliée ; (4) écarter les pièces (Coins) et les lots, qui ne sont pas du scellé à suivre, si l'utilisateur est d'accord.

### Étape 1a — données (14 déc. 2026)
- `tools/scelle-pk.mjs`, chaque nuit à 4 h 43 UTC (`.github/workflows/scelle.yml`, qui lance d'abord `tests/scelle_t.mjs`). Fichier `data/scelle-pk.json` : 374 Ko, 4 561 produits (pièces et lots écartés).
- Liaison aux extensions : nom de l'extension TCGdex (EN) au début du nom du produit, décidée par la majorité des produits d'une même extension Cardmarket. 1 817 produits reliés à 144 extensions, avec nom FR et date de sortie (une requête TCGdex par extension reliée). Le reste (tins, collections génériques, éditions asiatiques) n'a pas d'extension : recherche sur le nom anglais.
- Garde-fous : noms d'extension de 3 lettres ou moins ignorés (« XY », « 151 ») ; éditions asiatiques (JP, chinois, coréen, ID/TH) jamais reliées ; un produit ajouté depuis 2023 plus de 5 ans après la sortie de l'extension est un homonyme (ex. « Generations Start Decks » 2025). Une première règle à 3 ans écartait à tort les anciennes extensions : Cardmarket a ajouté en masse ses anciens produits entre 2015 et 2022.
- Jamais de fichier cassé : source illisible, trop courte, chute de plus de 20 % du nombre de produits ou fichier de plus de 3 Mo → fichier de la veille gardé ; TCGdex en panne → liens de la veille repris.
- Point à surveiller : le `fetch` de Node ne passe pas par le proxy de Claude Code sans `NODE_USE_ENV_PROXY=1 NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt` (inutile sur GitHub).

### Étape 1b — Ajouter (15 déc. 2026, non publiée)
- Ajouter (Pokémon seulement) : sélecteur « Cartes / Produits scellés » (réglage `addKind`), recherche par début de mot sur le nom anglais, l'extension FR et EN et le type (« ETB Évolutions Prismatiques » trouve l'ETB), filtres type (pastilles) et extension, tri plus récents / plus anciens / nom / prix. Vignette : pictogramme du type et extension ; + pour l'ajout rapide (Annuler), cœur pour la wishlist ; un appui ouvre l'ajout détaillé (quantité, prix d'achat, date).
- Tri « plus récents » : produits reliés à une extension d'abord. Sans cela, les éditions asiatiques sans extension (datées par leur ajout sur Cardmarket, ex. « CM1C: Mega Sky Streak ») passaient en tête. Elles restent dans la liste (pas de 5ᵉ adaptation sans accord).
- Exemplaire `kind:'sealed'`, id `cm:<id Cardmarket>`, langue FR, champs limités à `SEALED_KEYS` (tout autre champ rejeté, id piégé refusé). Prix pris dans le fichier de la nuit à chaque actualisation, jamais demandé à TCGdex.
- **Anciennes versions** (test avec la v-183) : elles gardent ces exemplaires tels quels, à l'affichage, à l'actualisation et à la synchro, sans erreur. Seul effet : leur actualisation demande en vain le prix à TCGdex (le dernier prix reste). `MIN_VERSION` inchangée.
- À publier avec 1c : jusque-là, un produit ajouté s'affiche dans la Collection comme une carte sans image, et sa fiche est celle d'une carte (version « v_undefined », gradation), sans erreur de script.

### Étape 1c — Collection, fiche, Valeur, export (15 déc. 2026, non publiée)
- Collection : vignette avec pictogramme, type et extension ; filtre « Tout / Cartes / Scellé », affiché seulement s'il y a du scellé ; le filtre de gradation ignore le scellé.
- Fiche simplifiée (`openSealedSheet`, ouverte par `openEntry`) : tendance et sa date, prix d'achat et date, plus-value (et total si plusieurs), pastille « i » toutes langues, historique des prix (même graphique que les cartes), lien « Voir sur Cardmarket » (recherche par le nom : l'adresse d'un produit par son id n'a pas pu être vérifiée d'ici), Modifier (quantité, achat, date, notes), Supprimer avec Annuler, « Je l'ai » pour un produit de la wishlist.
- Valeur : « dont scellé » à côté du nombre d'exemplaires ; pictogramme dans les classements (`eImg`, `eMeta`). Le compteur dit encore « N cartes » en comptant le scellé.
- Export tableur : colonne « type » en dernier (« Carte » ou « Scellé · ETB ») pour ne pas décaler les colonnes existantes.
- Mode Safe : le « Total » de la fiche est caché (il restait « Total : » vide).

### Étape 1d — alertes, extrêmes, contrôle béton (15 déc. 2026, non publiée)
- Alerte de prix depuis la fiche du scellé (bouton 🔔, même fenêtre que les cartes), vérifiée à chaque actualisation ; wishlist : vignette avec pictogramme et cloche.
- Serveur des notifications (appli fermée) : un id `cm:` lit une fois le fichier de la nuit sur le site de l'app, jamais TCGdex (`sealedDetails`, test dans `push_t.mjs`). **À coller dans Supabase par l'utilisateur** (`index.ts` régénéré) pour que les notifications du scellé partent ; sans cela, l'app vérifie quand même les alertes à l'ouverture.
- Données extrêmes : 1 500 cartes + 200 produits, nom très long, ×999 ; recherche dans 5 005 produits en 0,24 s (0,47 s avec un processeur ×6).
- Contrôle béton, détecteur « combinaisons » (320 / 412 / 1366, sombre / clair, FR / EN, Mode Safe) : textes cassés, texte qui sort de l'écran ou coupé en silence, panneau qui défile de côté, prix visible en Mode Safe. Il a trouvé : (1) dans Valeur → Mouvements, la quantité « ×999 » cachée derrière les points de suspension d'un nom long (déjà vrai pour les cartes) ; (2) à 1 366 px, les 9 types de produits poussaient la ligne des filtres hors de l'écran ; (3) le titre « Ajouter une carte » dans la vue du scellé. Tous corrigés, chacun avec un test permanent.
- Hors scellé, la batterie complète a sorti deux alertes du test du scan, examinées : (4) la fausse caméra « carte qui bouge » (±40 px sur un seul axe) retombait parfois 3 fois au même endroit et la photo partait à bon droit → mouvement de ±60 px dans les deux sens, le test note ce qu'il a vu ; (5) vrai défaut du journal du scan : à la 1re analyse, sans contour précédent, une carte immobile était notée « carte_bouge », puis le journal se taisait 2 s et « flou » n'apparaissait jamais sur un téléphone lent → corrigé dans `js/scan.js`, test permanent et sabotage.

### Étape 1e — langue de l'exemplaire (15 déc. 2026, publiée en v-185)
- Demande de l'utilisateur après la publication : savoir quelles langues il possède. Chaque exemplaire scellé garde sa langue (FR, EN, JA) ; un ajout rapide dans une autre langue crée un exemplaire à part (vignettes séparées dans Collection, comme les cartes) ; la pastille d'Ajouter compte toutes les langues. Le prix ne change pas (Cardmarket toutes langues) : texte de la pastille « i » ajusté. Les anciens exemplaires restent FR ; une langue inconnue (import, synchro) devient FR.
- Compatibilité (vérifiée dans `mergeData`) : une ancienne version (v-184) lit la langue comme FR et peut renvoyer FR au compte à la même date de modification ; l'appareil à jour garde sa langue (à égalité, la copie locale gagne) et la renvoie à sa synchro suivante. Seul risque : réinstaller l'app sur l'appareil à jour pendant qu'un autre appareil est encore en v-184. La v-184 n'a été en ligne que quelques heures et se met à jour seule : pas de `MIN_VERSION` (à décider par l'utilisateur).

### Étape 1f — fiche comme une carte, Ajouter aligné (15 déc. 2026, publiée en v-186)
- Demande de l'utilisateur (captures) : la fenêtre d'un produit était un petit formulaire en bas d'écran, alors qu'une carte ouvre une fiche complète. Nouvelle fiche `openSealedPage` : mêmes classes que la fiche d'une carte (`.sh-*`), pictogramme à la place de l'image, prix avec pastille « i », historique, ventes eBay (nom FR de l'extension + type pour un produit FR, nom anglais sinon, autres langues et lots exclus), barre ♡ / Ajouter ; produit possédé : onglets « Cet exemplaire » / « Marché ». Ajouter depuis la wishlist retire le produit de la wishlist (Annuler le remet).
- Le test a trouvé un vrai défaut avant livraison : en Mode Safe la fiche plantait (pastille « i » absente, branchement sans vérification). Corrigé, test permanent.
- Le détecteur « prix visible en Mode Safe » ne lisait que les blocs sans enfant : un prix collé à un bouton dans le même bloc lui échappait. Il lit désormais chaque morceau de texte (règle utile au Contrôle béton : chercher un texte interdit dans les nœuds de texte, pas seulement dans les blocs « feuilles »).

_Retours à noter ici._

### Étape 1g — logo de l'extension (16 déc. 2026, publiée en v-187)
- Pas d'image de produit dans la source Cardmarket : l'utilisateur a choisi le logo de l'extension. Le script de la nuit garde, pour chaque extension reliée, le chemin court du logo FR et EN (`fr/sv/sv08.5`, seulement sur assets.tcgdex.net) ; l'app prend celui de sa langue, sinon l'autre. Les extensions trop récentes (Règne Delta, 30ᵉ Anniversaire au 16 déc.) n'ont pas encore de logo chez TCGdex : nom en texte, le logo viendra seul.
- Dans la Collection, la liste des produits n'était lue qu'à la mise à jour des prix : sans elle, pas de logo. Elle est maintenant lue une fois quand un logo est demandé, puis la vue est redessinée.
- Tuiles « Dernières extensions » (ajoutées en 1f) retirées à la demande de l'utilisateur : la liste triée par date montrait déjà les mêmes produits en tête, et les extensions les plus récentes n'ont pas encore de logo.

### Étape 1h — noms français (16 déc. 2026, publiée en v-188)
- Cardmarket ne donne que le nom anglais. Analyse des 4 561 noms : les produits reliés s'écrivent « <extension anglaise> <formulation> » ; 41 formulations couvrent 859 des 1 817 produits reliés (313 sur 583 depuis 2023). Le reste contient presque toujours un nom de Pokémon (blisters, coffrets) : nom anglais gardé, jamais de mélange. Les produits sans extension (2 745, surtout éditions asiatiques et coffrets de Pokémon) restent en anglais.
- Vocabulaire validé par l'utilisateur : termes courants gardés (ETB, Display, Bundle, Booster, UPC), « Booster sleevé », « Kit d'Avant-Première », « Booster découverte » (Sampling Pack), « Coffre du collectionneur ».
- **1i (dessins, 16 déc.)** : un bandeau qui dépasse sa zone doit rester centré dessus (flex, pas grid : une piste de grille grandit vers la droite) et ne jamais sortir du carré (`--bw` par type, calculé depuis `logo-zones.json`) ; test permanent sur les 12 types à 320 px. En Mode Safe, le séparateur « · » est dans le bloc du prix masqué, sinon il reste seul. Les SVG chargés en `<img>` sont des documents séparés : pas de conflit d'ids de dégradés.
