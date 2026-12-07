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
_Compte rendu de l'étape 0, puis retours à noter ici._
