# Gleamvault — brief « Scan & gradation : RETEX 1 »

Décidé le 3 déc. 2026, suite aux premiers retours sur le scan en mode document (v-160). Suite directe de docs/briefs/scan-document. 8 points (+ A4 ajouté le 4 déc.) en 3 lots, à traiter dans l'ordre : le lot A rend les retours suivants exploitables, il passe donc en premier.

## Lot A — Diagnostic et ergonomie du scan

### A1. Journal du scan (point 3)
- Noter dans le journal d'erreurs pourquoi la photo automatique ne part pas, avec un code par raison : pas_de_contour, proportions, carte_coupee, flou, reflet_nom, reflet_numero, carte_bouge, trop_petite.
- Pas une ligne par image analysée : une ligne quand la raison change (ou au plus une toutes les 2 s), plus un résumé à la sortie du scan (durée, raison la plus fréquente, photo auto prise oui/non, ajustement manuel utilisé oui/non, photo importée oui/non).
- Aucune image dans le journal. Taille du journal plafonnée comme aujourd'hui.

### A2. Fenêtre « Ajuster les coins » (point 1)
- Pré-placement : partir du dernier contour vu par la caméra, même gris ou instable, ramené à la pleine résolution. Rectangle centré seulement s'il n'y a jamais eu de contour.
- Déplacer tout le cadre : glisser à l'intérieur du quadrilatère déplace les 4 coins ensemble, sans sortir de l'image. Les poignées gardent leur rôle coin par coin.
- Plus grand : la photo prend toute la place disponible dans la fenêtre. Zoom par pincement et par boutons +/−, avec déplacement de la vue. La loupe actuelle reste.
- Au clavier sur PC : flèches = coin sélectionné, Maj+flèches = cadre entier.
- Même composant pour l'outil de gradation, si c'est le cas aujourd'hui.

### A3. Reflets et photo automatique (point 2)
- Masque des zones saturées sur la carte redressée, croisé avec les zones OCR du jeu (nom, numéro / code d'extension).
- La photo automatique n'est bloquée que si le reflet tombe sur une de ces zones, avec la consigne « Reflet sur le nom, incline un peu » (ou « sur le numéro »).
- Reflet ailleurs : la photo part quand même, avec l'avertissement « Reflet sur la carte, vérifie le résultat ».
- Le déclencheur manuel n'est jamais bloqué.
- Tests : carte holo synthétique avec reflet sur l'illustration (photo prise + avertissement), sur le nom (bloquée), sur le numéro (bloquée).

### A4. Scanner une photo déjà prise (ajouté le 4 déc.)
- Demande : pouvoir utiliser une photo de la galerie au lieu de la caméra. Le brief scan-document le prévoit déjà (import qui passe par le même redressement), et le point B1 montre que l'import fonctionne. D'abord vérifier ce qui existe, puis compléter ce qui manque :
  - bouton « Importer une photo » bien visible dans l'aperçu caméra (pas caché dans un menu), et proposé d'office si la caméra est refusée ou absente (PC) ;
  - même parcours que la caméra : détection du contour, contrôle flou/reflet avec la même règle qu'en A3, fenêtre des coins A2 si besoin, puis reconnaissance ;
  - formats acceptés : ceux du navigateur (JPEG, PNG, WebP ; HEIC selon le téléphone, sinon message clair) ; orientation EXIF respectée ; grandes photos réduites avant analyse sans perte de précision sur les coins ;
  - aucune photo gardée ni envoyée, comme pour la caméra.
- Tests : import d'une photo synthétique (bon cas, carte tournée à 90° par EXIF, photo très grande, fichier non image), et bouton présent quand la caméra est refusée.

## Lot B — Précision du contour

### B1. Bord extérieur perdu en mode direct (point 6)
- L'analyse sur 320 px ne garde que 16 droites, et le bord de la carte en est parfois exclu, alors que l'import le trouve. Le problème existait avant la v-160.
- Pistes, à mesurer avant de choisir :
  - garder plus de droites (32 à 48) avec une suppression des quasi-doublons (angle et position proches) pour éviter que les droites parallèles d'un même motif prennent toute la place ;
  - réserver des places aux droites longues proches du bord du cadre ;
  - si aucun quadrilatère n'est trouvé sur une image stable, refaire une seule analyse de cette image à 640 px.
- Critère : en direct, le contour est trouvé sur les mêmes images de test que l'import. Fluidité à vérifier avec un processeur ralenti ×6.

### B2. Cartes à double bord (point 4)
- Cas : pochette noire et bordure argent (exemple : Zorua). Le contour n'est juste qu'à quelques % près, et parfois un peu de travers.
- Ajouter un affinage sur la photo en pleine résolution : pour chaque côté du contour trouvé, chercher le bord réel dans une bande étroite (± quelques % de la largeur), ajuster une droite, puis recalculer les coins par intersection.
- En cas de contours imbriqués, retenir celui dont les proportions sont les plus proches de 63/88.
- Test synthétique : carte argentée dans une pochette noire, tournée et en perspective, avec un objectif d'erreur sur les coins inférieur à 1 % de la largeur de la carte et d'angle inférieur à 0,5°.

### B3. Veine du bois au coin (point 5)
- Le cas rate encore 2 fois sur 12, et le test l'affiche à chaque passage.
- Pistes : pénaliser les droites qui ont beaucoup de voisines parallèles (signature d'une veine ou d'un motif) ; vérifier que chaque côté retenu sépare bien deux zones de couleur différentes sur toute sa longueur (carte d'un côté, fond de l'autre).
- Objectif : 12/12. Si ce n'est pas atteignable, le test garde l'affichage du cas, et le compte rendu explique pourquoi.

## Lot C — Gradation et étuis

Principe commun : mieux vaut aucune mesure qu'une mesure fausse. En cas de doute, afficher « Mesure incertaine, sors la carte de son étui » plutôt qu'un centrage.

### C1. Étui qui remplit presque toute la photo (point 7)
- Si le contour trouvé touche ou frôle les bords de la photo, ne pas le prendre pour la carte : chercher un contour intérieur aux proportions 63/88.
- S'il n'y en a pas, ne donner aucune mesure et afficher la consigne « Recule un peu : la carte doit être entière dans la photo, avec un peu de fond autour ».

### C2. Étui au rebord clair sur fond sombre (point 8)
- L'ancienne règle de l'étui se trompe parfois sur un verso bleu posé sur fond sombre. Il faut une signature d'étui plus sûre : un second contour intérieur parallèle à écart à peu près constant sur les 4 côtés, avec une bande claire étroite et uniforme entre les deux. Un verso bleu n'a pas ce double contour.
- Étendre le message « sors-la de son étui » une fois cette règle fiable.
- Tests obligatoires dans les deux sens : étui à rebord clair sur fond sombre (doit être détecté), verso bleu sur fond sombre (ne doit pas l'être), plus les cas actuels.

## Règles communes
- Rien ne change pour la CSP, aucun on…=, aucune bibliothèque, aucune photo gardée ni envoyée.
- Chaque texte en FR et en EN.
- Chaque point laisse un test permanent dans tests/, et chaque détecteur est vérifié en sabotant le calcul.
- Version partout à jour (tools/bump.mjs), notes du projet et carte du code mises à jour.
- À la fin des 3 lots : Contrôle béton.

## À valider par l'utilisateur après la mise à jour
- Fenêtre des coins : pré-placement, déplacement du cadre, zoom, sur téléphone.
- Carte holo sous une lampe : photo prise avec avertissement, ou bloquée seulement si le reflet tombe sur le nom ou le numéro.
- Import d'une photo déjà prise depuis la galerie du téléphone (bouton facile à trouver, carte bien reconnue).
- Zorua (double bord) et une carte posée sur la table en bois.
- Gradation : carte en étui qui remplit la photo, étui à rebord clair sur fond sombre, verso bleu sur fond sombre sans étui.
- Envoyer le journal d'erreurs après quelques scans ratés.

## RETEX
Retours à noter ici (date, ce qui a marché ou pas).
- 3 déc. 2026 — Lot A fait. A1 : journal du scan (source `scan`), une ligne quand la raison change (au plus une toutes les 2 s) + résumé à la sortie (durée, direct / import, raison la plus fréquente, photo auto, coins à la main) ; le journal reste à 20 lignes, dont 12 au plus pour le scan, qui partent les premières (une vraie erreur n'est jamais chassée). Les tests et le Contrôle béton ne comptent pas ces lignes comme des erreurs. Code `proportions` : quadrilatère aux côtés nets refusé pour ses seules proportions (les 12 plus grands sont réessayés, seulement quand rien n'est retenu).
- Constat A1 (mesuré) : en direct, le seuil de flou (0,035) n'est franchi sur l'aperçu qu'au-delà de ≈ 45 px de flou sur une photo de 1 500 px (netteté 1,34 nette, 0,50 à 14 px, 0,05 à 40 px) ; le code `flou` y sera donc rare. La photo en pleine résolution reste contrôlée (« Photo floue »). Réglage non changé (pas demandé) : à revoir avec les journaux reçus.
- A2 : la fenêtre des coins part du dernier contour vu par la caméra (même gris), ramené à la pleine résolution ; glisser à l'intérieur déplace le cadre (sans sortir de la photo) ; zoom au pincement, aux boutons + / −, à la molette et aux touches + / − ; vue déplacée au doigt hors du cadre quand on a zoomé ; Maj + flèches = cadre entier (5 px d'écran par appui ; avant : coin choisi × 10). La gradation n'utilise pas cette fenêtre (elle ajuste des lignes).
- A3 : reflet = pixels brûlés (≥ 250 sur les 3 couleurs) ; zone lue gênée au-delà de 5 % (Pokémon : nom + 2 zones du numéro ; One Piece : numéro ; Magic : nom + code d'extension). Reflet ailleurs : photo prise, consigne « Reflet sur la carte, vérifie le résultat » en direct, puis avertissement sous l'échec ou ajouté au message du résultat. Déclencheur : jamais bloqué (pas d'écran « Reflet sur le nom » après une photo prise au déclencheur, seulement l'avertissement). Photo importée : reflet sur une zone lue → écran Reprendre / Continuer quand même / Ajuster.
- 3 déc. 2026 — Lot B fait. B1 (mesuré sur 102 photos, mode direct) : 320 px / 16 droites (avant) 69 ; 32 ou 48 droites 69 ; suppression élargie des quasi-doublons 61 à 68 (et l'import baisse) ; places réservées par orientation 61 ; nouvel essai à 640 px 69 à 71 ; toujours 640 px 58 ; 400 px 73 ; **360 px 74** (import : 72). Cause réelle : à 320 px, la règle de l'étui ne voit plus la bande de plastique, pas le nombre de droites. Choix : aperçu à 360 px (`SCAN_PREVIEW`), fluidité ×6 vérifiée. Régression trouvée au passage (bord orangé sur bois : vrai côté refusé comme « prolongement » à cause d'une veine) → un côté qui sépare nettement deux zones reste accepté (`cgSep`). Après : 77/106 en direct contre 75/106 à l'import ; restent les One Piece en étui sur fond sombre (limite connue, affichée).
- B2 : avant, 0/72 photos dans l'objectif (coins à 2,7–3,1 % : c'est toujours la pochette qui est prise). « Les proportions les plus proches de 63/88 » ne peut pas trancher seul : pochette 0,7235 contre carte 0,716 (1 %), alors qu'une légère perspective fausse les proportions de 2 à 3 %. Fait à la place : affinage en pleine résolution (`cgSleeve`) qui cherche, sur chaque côté, le bord de la pochette (vers le sombre, jamais plus de 0,6 mm à l'intérieur du côté trouvé) puis, 0,6 à 2 mm plus loin, le bord net de la carte (vers le clair), sur les 3/5 de chacun des 4 côtés, puis ajuste les droites et recoupe les coins. Garde-fou testé : carte sans pochette avec un liseré sombre imprimé dans sa bordure → jamais rognée au liseré. Conditions essayées puis retirées faute de cas qui les justifie (aucun sabotage attrapé) : bande sombre unie, écart constant sur les 4 côtés (qui refusait en plus une carte décalée dans sa pochette), et la règle « bordure unie » ajoutée pendant B1 (rendue inutile par `cgSep`). Après : Pokémon 24/24 (coins < 1 %, angle ≤ 0,13°). One Piece et Magic gardent la pochette (bordure noire invisible dans une pochette noire) : jamais rognées, centrage de la gradation non concerné (elle a ses propres lignes à ajuster).
- B3 : toujours 10/12, objectif non atteint. Pistes du brief mesurées : côté qui doit séparer deux zones 10/12 ; droites voisines parallèles pénalisées 7/12 (et le jeu complet baisse de 72 à 65). Autres essais : plus de droites (22 à 40) 10/12 ; un seul côté « autre » admis 10/12 (retiré, sans effet). Pourquoi : les bords de la pochette sont bien trouvés, mais une veine parallèle au haut de l'étui, juste au coin de la carte, forme avec les côtés de l'étui un contour mieux noté, et le garde-fou qui évite de prendre le cadre intérieur d'une carte sans étui refuse alors de trancher. Le test affiche le cas à chaque passage et échoue s'il descend sous 10/12.
- Limite trouvée pendant B2 (même résultat sans l'affinage de B2 : elle vient de la détection) : carte à liseré sombre imprimé dans sa bordure, posée sur un fond de la teinte de la bordure (bordure jaune sur bois foncé, argent sur fond clair) : le bord de la carte ne se voit pas et la détection prend le liseré (carte rognée de ≈ 2 mm). À surveiller.
- 3 déc. 2026 — Lot C fait. Mesuré avant : dans tous les cas d'étui, un centrage faux était affiché (celui de l'étui, ex. 50/50 pour une carte à 55/45) : étui qui remplit la photo 0/5, étui au rebord clair sur fond sombre 0/12 ; verso bleu sur fond sombre sans étui bien mesuré 6/6.
- C1 : contour à moins de 2 % du bord de la photo (`GC_EDGE` ; les cartes normales des tests sont à 2,7 % au plus près, les étuis qui remplissent la photo à 1,3–1,7 %) → jamais mesuré : une carte entière à l'intérieur (proportions 63/88 à 2 % près, loin du bord) → « Mesure incertaine, sors la carte de son étui », sinon « Recule un peu : la carte doit être entière dans la photo, avec un peu de fond autour ». Après : 4/4 étuis qui remplissent la photo reconnus. Cas laissé : étui plus grand que la photo, carte entière visible → la carte est mesurée (juste dans le test : 55,5 pour 55).
- C2 : signature du rebord clair (`cgRim`) : juste à l'intérieur du contour, un bord vers le clair puis vers le sombre 0,3 à 2,2 mm plus loin, avec le fond des deux côtés (à travers le plastique : de 10 plus sombre à 60 plus clair), sur les 3/5 des 4 côtés, largeur à peu près constante. Après : 12/12 ; aucune fausse alerte sur 36 photos sans étui (dont verso bleu sur fond sombre, où l'ancienne règle « clair » se trompe : elle reste sans effet sur la gradation). Pièges testés : bordure blanche étroite, bordure blanche avec illustration sombre (scène de nuit) sur table sombre, carte décentrée. Message de l'étui renommé « Mesure incertaine, sors la carte de son étui (et de sa pochette) : le plastique fausse les bordures. »
- Limite vue pendant C (hors du lot) : bordure de 0,8 mm d'un côté → centrage mesuré à ≈ 3,5 points près (65,4 pour 68,9) ; affichée par le test. À surveiller.
- 3 déc. 2026 — Contrôle béton : défaut trouvé sur processeur ralenti ×6 (aperçu plus lourd depuis B1) : la ½ s de contour stable pouvait ne compter que 2 analyses, et une carte qui bougeait, tombée deux fois au même endroit, déclenchait la photo automatique. Désormais il faut aussi 3 analyses stables d'affilée (`SCAN_STILL_N` ; sans effet sur un téléphone normal, qui en fait 4 à 5 dans la ½ s). Test permanent : analyse ralentie à 250 ms → photo à la 4e analyse (ancienne règle : dès la 2e).
- 4 déc. 2026 — A4 fait. Mesuré avant (nouvelle partie `importer` du test) : 9/13 déjà bons — import par le même parcours que la caméra (contour, redressement, reflets A3, coins A2, reconnaissance), orientation EXIF respectée, photo de 48 Mpx réduite à 2 400 px avec des coins à 0,3 px, bouton « Importer une photo » visible à côté du déclencheur et mis en avant si la caméra est refusée ou absente (PC). Manquait : un fichier illisible n'affichait que « Fichier invalide », sans issue. Ajouté : message « pas une photo lisible (JPEG, PNG ou WebP) », message HEIC avec la solution (iPhone : « Le plus compatible »), bouton « Reprendre une photo », aperçu vide masqué. Constat : Chrome applique toujours l'orientation EXIF (aucune option ne l'en empêche) ; le sabotage simule donc un navigateur qui l'ignore. Aucune photo gardée : l'adresse provisoire de la photo est aussi libérée quand elle est illisible.
- 6 déc. 2026 — Retour de l'utilisateur sur la v-162 : il cherchait l'import dans « Vérifier pour la gradation », où le bouton photo ouvrait seulement l'appareil photo (`capture`). Ajouté (v-163, à sa demande) : « Importer une photo » (galerie) au recto et au verso, même analyse (étui, recul, flou, reflets, centrage) ; fichier illisible → même message clair que le scan, HEIC compris. Constat en testant : un bouton `.btn` reste visible malgré l'attribut `hidden` (la règle de style l'emporte) ; à savoir avant de masquer un bouton par `hidden`.
- 6 déc. 2026 — À la demande de l'utilisateur (« la précision du scan ne peut pas servir à la gradation ? » : le contour est déjà le même code ; ce qui manquait, c'était la caméra guidée), v-164 : « Photo du recto / du verso » ouvre la caméra guidée du scan **dans** la fenêtre de la gradation (`scanLive` option `host`, sinon la nouvelle fenêtre effaçait la vérification en cours) ; photo prise en 2 000 px comme une photo importée ; tout reflet sur la carte bloque la photo automatique (« Reflet sur la carte, incline un peu : il fausserait la mesure »), pas seulement sur le nom ou le numéro ; Annuler, Importer, fermeture et arrière-plan arrêtent la caméra ; sans caméra utilisable par la page, l'appareil photo du téléphone comme avant ; séances notées « gradation » dans le journal du scan. Mesuré à travers une fausse caméra de 1 500 × 1 900 : 52,1 pour 52. Constat : Annuler arrête la caméra par deux chemins (direct + guetteur), chacun suffit ; le sabotage casse les deux.
