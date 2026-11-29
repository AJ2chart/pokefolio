# Gleamvault — journal des décisions

Une ligne par choix tranché par l'utilisateur : la date, le quoi, le pourquoi. Le plus récent en bas.
Les notes détaillées restent dans le Projet claude.ai « Gleamvault » ; ce fichier est la référence commune au Projet et à Claude Code.

## Produit
- Nov. 2026 — Reconstruire l'app à partir de l'ébauche Perplexity (pokefolio.pplx.app), qui n'était qu'un brouillon.
- Nov. 2026 — Recherche française et anglaise séparées, bascule par drapeau : un nom français doit renvoyer les cartes françaises, pas leur traduction anglaise.
- Nov. 2026 — Utilisable sur PC et téléphone comme une app (PWA) ; l'ajout par scan depuis le téléphone est un gros plus.
- Nov. 2026 — Comptes avec synchronisation (Supabase), chacun sa collection ; usage sans compte possible sur un seul appareil. Objectif : pouvoir ouvrir l'app à d'autres, avec potentiellement beaucoup d'utilisateurs.
- Nov. 2026 — Connexion : mot de passe de 8 caractères minimum, bouton pour l'afficher, fenêtre dédiée « Mot de passe oublié ».
- 25 nov. 2026 — Renommée **Gleamvault** (ex-Pokéfolio), car l'app s'ouvrira à d'autres jeux : les textes publics ne doivent pas se limiter à Pokémon. Les noms internes (`pf_*`, base `pokefolio`, table `user_data`) restent inchangés pour ne pas casser les données.
- 25 nov. 2026 — Multi-jeux en navigation hybride (rien ne change pour qui ne collectionne qu'un jeu) ; Magic d'abord (sources les plus fiables), puis One Piece et Yu-Gi-Oh!. Un testeur de l'entourage couvre One Piece.
- 25 nov. 2026 — Pas de publication large pour l'instant.

## Technique et coûts
- Nov. 2026 — Aucun service payant pour le moment. Scan gratuit : lecture du texte dans le navigateur et reconnaissance par l'image ; le scan par IA est écarté (peut-être plus tard).
- Nov. 2026 — Pas de clé développeur eBay : prix via TCGdex / Scryfall / OPTCG, liens vers les ventes réussies eBay.
- Nov. 2026 — Code hébergé sur un dépôt GitHub public, app servie par GitHub Pages (branche `main`).
- Nov. 2026 — Nom de domaine et envoi des e-mails de connexion par un SMTP (Resend, Brevo…) : gardés de côté, à revoir après la phase de test et le travail sur l'interface.

## Organisation
- 22–25 nov. 2026 — Méthode « Contrôle béton » adoptée et détaillée (voir CLAUDE.md et la skill `controle-beton`).
- 25 nov. 2026 — Le Projet claude.ai sert à réfléchir et décider ; Claude Code sur le dépôt sert à développer (consignes dans `CLAUDE.md`).
- 25 nov. 2026 — Les tests sont toujours enregistrés dans `tests/` (des suites gardées seulement dans /tmp avaient été perdues).
- 29 nov. 2026 — Journal des décisions tenu dans ce fichier, pour que Claude Code y ait accès.

## Idées gardées de côté
- Outil de vérification du centrage des cartes avant gradation (mesure recto/verso, note maximale possible PSA / BGS / CGC), avec une pastille « candidate / à vérifier » dans la collection.
