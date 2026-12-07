# Gleamvault — brief « Gradation : précision »

Validé par l'utilisateur le 7 déc. 2026. Objectif : une mesure du centrage **au plus près de la note réelle**, avec **une seule photo par face** dans le cas normal. Suite de `gradation-centrage.md` (y lire les décisions déjà prises).

## Constat (v-164, `js/gradation.js`)
- Carte redressée à `GC_K` = 12 px/mm (756 × 1056). Le cadre intérieur est cherché sur 41 lignes par côté, au dixième de pixel, avec une médiane (`gcFrameSide`). Le bord extérieur, lui, est **déduit des 4 coins** (lignes `ol/or/ot/ob` = bords de l'image redressée).
- Incertitude fixe `GC_U` = 1 point.
- Ordre de grandeur : bordure d'environ 3 mm → **1 point de centrage ≈ 0,06 mm ≈ 0,7 px**. On est à la limite de la finesse de l'image.

## À faire, dans l'ordre (mesurer le gain de chaque étape)
1. **Banc de mesure d'abord** : dans `tests/gradation_t.py`, une partie `precision` qui donne l'erreur moyenne et l'erreur maximale (en points) sur les photos fabriquées : 3 jeux, recto et verso, centrages variés (50/50 à 70/30), légère perspective, flou léger, bruit, distorsion d'objectif en barillet. Noter le résultat de la v-164 comme référence dans ce brief (section RETEX). Chaque étape suivante doit faire baisser l'erreur sans en faire monter aucune autre.
2. **Redressement plus fin** : 24 px/mm quand la photo d'origine a assez de pixels sur la carte (sinon 12, comme aujourd'hui). Surveiller le temps de calcul et la mémoire sur un téléphone ralenti ×6.
3. **Bord extérieur mesuré** sur la carte redressée, comme le cadre intérieur (beaucoup de lignes, sous-pixel, médiane), au lieu de le prendre aux bords de l'image. Le centrage = rapport des distances bord extérieur ↔ cadre intérieur mesurées **sur les mêmes lignes**.
4. **Incertitude calculée** pour chaque face (dispersion des lignes des deux bords, netteté `cgQuality`, biais `gcSkew`) à la place du ± 1 fixe. Affichage « 53/47 (± 0,8) ». La pastille « Candidate » n'apparaît que si **toute la fourchette** passe le seuil PSA 10 / CGC Gem Mint 10 ; sinon « Limite ».
5. **Déformation de l'objectif** : comparer le centrage du haut, du milieu et du bas de la carte (tranches). Si l'écart dépasse l'incertitude, élargir la fourchette et afficher le conseil « Recule un peu et zoome ×2 ».
6. **2ᵉ photo seulement en option** : quand le résultat est « Limite », proposer « Affiner avec une 2ᵉ photo (carte tournée d'un demi-tour) ». On fait la moyenne des deux mesures, en remettant les côtés dans le bon ordre. Si les deux mesures s'écartent trop : « Mesure instable, reprends une photo ». Le parcours normal reste à **une photo par face**.
7. **Blanchiment aussi au recto** (même méthode que le verso, `gcWhitening`), avec seuils réglés sur le banc.
8. **Comparaison avec les vraies notes** : sur un exemplaire gradé (`grade.co`), un champ facultatif « Centrage indiqué par la société » quand elle le donne. Dans « Vérifier pour la gradation », une ligne « Écart moyen de tes mesures avec les vraies notes : … (N cartes) » dès qu'il y a 3 cartes. Rien n'est envoyé : tout reste dans les données de l'utilisateur (synchronisées comme le reste, champ validé dans `cleanGc` ou équivalent).

## Contraintes
- Aucune photo gardée ni envoyée. Aucune bibliothèque. CSP inchangée.
- Les barèmes datés (`GRADE_CENTER`) ne changent pas.
- Les tests existants de `gradation_t.py` restent verts (± 1 point tenu, partout où c'était le cas).
- Textes FR / EN.

## Tests (dans `tests/`)
- `--only precision` (banc ci-dessus), avec objectif : erreur maximale ≤ 0,5 point sur les photos nettes, ≤ 1 point avec la distorsion d'objectif.
- Incertitude : plus large sur une photo floue ou de biais. « Candidate » jamais affichée quand la fourchette touche le seuil.
- 2ᵉ photo : proposée seulement si « Limite », moyenne correcte, mesures incohérentes → message.
- Blanchiment au recto : coin blanchi détecté, carte saine non signalée.
- Comparaison avec les vraies notes : saisie, sauvegarde piégée, synchro, écart affiché à partir de 3 cartes.
- Écrans : 320 / 412 / 1366, sombre / clair, FR / EN, téléphone ralenti ×6.

## Fin
Contrôle complet, captures, puis **accord de l'utilisateur** avant `git push` sur `main`. Gros chantier : proposer un **Contrôle béton** à la fin.

## À valider par l'utilisateur
- 3 vraies cartes déjà gradées : mesure de l'app comparée à la note reçue.
- Une carte « Limite » : la proposition de 2ᵉ photo apparaît et la moyenne est cohérente.

## RETEX
_Référence v-164 du banc de mesure, puis retours à noter ici._
