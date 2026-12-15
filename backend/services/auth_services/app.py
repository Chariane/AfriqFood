"""Point d’entrée historique vers l’API unifiée AfriqFood.

L’application complète regroupe les routes d’authentification, de profil,
de commandes, de menus et de paramètres sur un seul serveur.
"""
from app.main import app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=7002, reload=True)
