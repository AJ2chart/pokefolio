# Gleamvault — brief « Revue d'interface : à corriger d'abord » (lot 16)

Demandé par l'utilisateur le 24 déc. 2026, après une revue de l'interface de la v-198 (Chrome sans écran, collection fictive, 320 / 390 / 768 / 1440 px, sombre et clair).
Suite (améliorations et finitions) : `revue-ui-2.md`, lot 17. Ne pas la commencer ici.

## 1. Modifier un exemplaire : la saisie se perd
- **Constat** : pendant « Modifier », la barre du bas reste affichée avec « ＋ Ajouter un exemplaire » en jaune. Elle recouvre « Annuler / Enregistrer » (vu à 390 et 1440 px).
  Un prix payé saisi puis un appui sur ce bouton : l'éditeur se ferme, le prix est perdu, sans message.
- **Cause vérifiée** : `js/fiche.js` met bien `hidden` sur `.sheet-cta` quand `st.editing` est vrai, mais `.sheet-cta{display:flex}` (`styles.css`) l'annule.
  Essayé : `.sheet-cta[hidden]{display:none}` fait disparaître la barre, et « Enregistrer » est visible à 390 et 1440 px.
- **À faire** : ajouter cette règle. À 320 × 640, « Enregistrer » reste sous le bas de l'écran (y = 692) : c'est normal si l'on peut descendre jusqu'à lui ; le vérifier, clavier ouvert compris.
- **Fermeture avec ✕, Échap, retour du téléphone ou appui à côté** : si un champ a changé, demander « Abandonner les modifications ? » (« Continuer » / « Abandonner »). Rien si rien n'a changé.
  Attention : `confirmBox` passe par `openModal`, qui **remplace** la fiche ; la question doit s'afficher par-dessus la fiche, sans la détruire, et sans casser l'historique du bouton retour.
- Même question pour le formulaire « Ajouter un exemplaire » commencé, et vérifier la fiche d'un produit scellé (`js/scelle.js`, sa barre n'a pas de `hidden`).

## 2. Collection : recherche ou filtre sans résultat
- **Constat** : la page est vide sous les filtres, comme si les cartes avaient disparu.
- **À faire** (`draw` de `viewCollection`, `js/collection.js`) : si `list` est vide, « Aucune carte pour « zzzz » » (ou « Aucune carte avec ces filtres » sans texte cherché) et un bouton « Effacer les filtres ».
  Le bouton vide la recherche, l'extension, la langue, la gradation et Tout / Cartes / Scellé, mais **garde le tri**. Reprendre le style `.empty`.

## 3. « ⚠ 2 à vérifier » illisible en thème clair
- **Constat** : `.sumbar .sb-chk` est en `#ffb020` dans les deux thèmes ; contraste de 1,7 en clair (minimum 4,5).
- **À faire** : `#975a00` en thème clair, comme `.p-age.old`. Le thème sombre ne change pas.
- `tests/a11y_t.py` mesure déjà les contrastes mais sa collection n'a aucun prix suspect : en ajouter un, sinon la pastille n'est jamais affichée.

## 4. Cartes de la Collection et de la Wishlist au clavier (PC)
- **Constat** : Tab passe des filtres au bas de page ; les vignettes (`<div class="tile" data-uid>`, `entryTile`) ne reçoivent jamais le focus dans la Collection. Même fonction pour la Wishlist.
- **À faire** : ouvrir une carte au clavier (Tab puis Entrée), avec un contour visible, et retrouver la même vignette en fermant la fiche.
  Ne pas mettre `role="button"` sur toute la vignette de la Wishlist : elle contient déjà des boutons (cloche, ✕, étoile). Piste : un vrai bouton sur le nom ou l'image.
- Le toucher, le maintien du doigt et le défilement par pages (120 vignettes) ne changent pas.

## Tests permanents
Un par point, chacun avec son sabotage :
- 1 : `tests/formulaire_t.py --only modifier` : barre réellement invisible (`getComputedStyle`, pas l'attribut), « Enregistrer » touchable (`elementFromPoint`) ; question posée si un champ a changé, pas sinon ; « Continuer » garde la saisie.
- 2 et 4 : `tests/coll_t.py`. 3 : `tests/a11y_t.py`.
- FR et EN, sombre et clair, 320 / 412 / 1366, Mode Safe.

## Critère de fin
Les 4 points corrigés, un test par point, contrôle complet à 0 point, puis accord de l'utilisateur avant `git push` sur `main`.

## RETEX
_Retours à noter ici._
