# Déployer AfriqFood

Architecture cible : React sur Netlify, API FastAPI sur Render et PostgreSQL sur Neon.

## 1. Préparer PostgreSQL sur Neon

1. Créer un projet PostgreSQL Neon et une base dédiée à AfriqFood.
2. Récupérer l’URL de connexion PostgreSQL avec SSL et la garder privée.
3. Dans Render, enregistrer cette valeur comme `DATABASE_URL` (variable secrète). Ne pas la mettre dans le dépôt ni dans une variable `REACT_APP_*`.

Au démarrage, l’API crée les tables déclarées dans `backend/app/models.py`. La base est neuve : les tables sont créées, mais les données présentes dans la base locale ne sont pas transférées automatiquement.

## 2. Publier l’API sur Render

1. Relier le dépôt Git à Render et créer le service à partir du fichier `render.yaml`.
2. Renseigner les variables marquées comme secrètes dans le tableau de bord Render : `DATABASE_URL`, les paramètres `EMAIL_*` et les clés FedaPay.
3. Utiliser les identifiants FedaPay de l’environnement de test tant que les paiements réels ne sont pas activés. Garder `FEDAPAY_SECRET_KEY` uniquement sur Render.
4. Une fois le service démarré, vérifier `https://<adresse-render>/health`.

`SECRET_KEY` est générée par Render. Après la création du site Netlify, remplacer `FRONTEND_ORIGINS` par son origine exacte, par exemple `https://nom-du-site.netlify.app` (sans chemin final).

## 3. Publier React sur Netlify

1. Relier le même dépôt à Netlify. `netlify.toml` définit déjà le dossier `frontend`, la commande de build et le dossier publié.
2. Dans les variables d’environnement Netlify, définir les variables `REACT_APP_*_API_URL` avec l’adresse publique Render, sans slash final. Les noms attendus figurent dans `frontend/.env.example`.
3. Définir `REACT_APP_STATIC_URL` à `https://<adresse-render>/static`.
4. Définir `REACT_APP_FEDAPAY_PUBLIC_KEY` avec la clé **publique** FedaPay appropriée à l’environnement.
5. Relancer le déploiement Netlify après l’ajout ou la modification des variables : elles sont intégrées au build React.

## À régler avant une mise en production

- **Fichiers téléversés :** les images envoyées par l’administration sont stockées dans `backend/static`. Le stockage local d’un service Render gratuit est éphémère ; ces images peuvent disparaître lors d’un redéploiement ou d’un redémarrage. Pour les conserver, prévoir un stockage persistant ou un service d’objets compatible, ce qui peut entraîner des frais. Les images déjà incluses dans le dépôt restent déployées avec l’application.
- **Offre Render :** l’offre gratuite convient à une démonstration, avec mise en veille et réveil à la première requête. Pour un service destiné à des utilisateurs, choisir une instance adaptée et contrôler les limites et tarifs affichés au moment de la souscription.
- **Secrets Git :** des fichiers `.env` ont été présents dans l’historique Git. Si leurs valeurs étaient réelles, les remplacer avant le déploiement, même si les fichiers ont depuis été supprimés. Ne jamais partager ces valeurs dans une conversation ou les enregistrer dans le frontend.
- **FedaPay :** le callback doit être configuré dans le tableau de bord du prestataire avec l’URL de l’API Render correspondant à la route `/paiement/callback`. Valider le flux en mode test avant d’activer les paiements réels.
