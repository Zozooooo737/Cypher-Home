// Compte applicatif du serveur : lecture et écriture sur la base cypherhome seulement.
// Exécuté par l'image mongo en tant que root, une seule fois (volume de données vide).
db.getSiblingDB("cypherhome").createUser({
  user: process.env.MONGO_APP_USERNAME,
  pwd: process.env.MONGO_APP_PASSWORD,
  roles: [{ role: "readWrite", db: "cypherhome" }],
});
