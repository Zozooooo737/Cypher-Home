# Couche base de données (PyMongo)

Complète `CLAUDE.md` (racine) et `server/CLAUDE.md`. MongoDB est lancé par Docker (voir `docker/`) ; ici se trouve seulement le code Python qui l'utilise.

- Une seule couche d'accès : le serveur et le dashboard passent par ce module, jamais par des requêtes MongoDB dispersées dans le code.
- **Schéma validé (P5.1)** : `DECISIONS.md`, section « Modèle de données (D7) » (collections, champs, index TTL, valeurs initiales de `config`). Il fait foi : ne pas le recopier ici, ne pas s'en écarter sans validation de l'étudiant.
- Connexion via variables d'environnement (`.env` non versionné). Pas de mot de passe en dur.
- Fournis un petit script de remplissage avec de fausses données pour tester serveur et dashboard.
