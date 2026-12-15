from __future__ import annotations

import getpass
import os
import secrets
import sys
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from dotenv import dotenv_values
from passlib.context import CryptContext
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.models import Base, Category, FooterSettings, Menu, User

BACKEND = Path(__file__).resolve().parent
ENV = dotenv_values(BACKEND / ".env")
PASSWORDS = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Photos de démonstration du catalogue. Pexels : licence Pexels, pages sources ci-dessous.
# Fufu : Umuhiera, CC0 1.0, Wikimedia Commons. Les prix sont des exemples en FCFA.
PHOTO_DIR = BACKEND / "static" / "images" / "menus"
PHOTOS = {
    "jollof": ("afriqfood-jollof.jpg", "https://images.pexels.com/photos/13915043/pexels-photo-13915043.jpeg?auto=compress&cs=tinysrgb&w=1200"),
    "atassi": ("afriqfood-atassi.jpeg", None),
    "amiwo": ("afriqfood-amiwo.jpg", "https://images.pexels.com/photos/5860587/pexels-photo-5860587.jpeg?auto=compress&cs=tinysrgb&w=1200"),
    "tilapia": ("afriqfood-tilapia.jpg", "https://images.pexels.com/photos/30635698/pexels-photo-30635698.jpeg?auto=compress&cs=tinysrgb&w=1200"),
    "alloco": ("afriqfood-plantain.jpg", "https://images.pexels.com/photos/19781591/pexels-photo-19781591.jpeg?auto=compress&cs=tinysrgb&w=1200"),
    "igname": ("afriqfood-igname.jpg", "https://commons.wikimedia.org/wiki/Special:FilePath/Fufu_with_groundnut_soup.jpg?width=1200"),
    "riz_boeuf": ("afriqfood-riz-boeuf.jpg", "https://images.pexels.com/photos/21385827/pexels-photo-21385827.jpeg?auto=compress&cs=tinysrgb&w=1200"),
    "akassa": ("afriqfood-akassa.jpg", "https://commons.wikimedia.org/wiki/Special:FilePath/Banku_and_groundnut_soup_01.jpg?width=1200"),
    "bissap": ("afriqfood-bissap.jpg", "https://images.pexels.com/photos/2672942/pexels-photo-2672942.jpeg?auto=compress&cs=tinysrgb&w=1200"),
    "gingembre": ("afriqfood-gingembre.jpg", "https://images.pexels.com/photos/35532831/pexels-photo-35532831.jpeg?auto=compress&cs=tinysrgb&w=1200"),
}

# Crédits photo : Atassi fourni par l’utilisatrice; autres photos Pexels et Wikimedia Commons.
# Pexels : https://www.pexels.com/photo/rice-with-fish-and-vegetables-on-a-serving-dish-13915043/
# Pexels : https://www.pexels.com/photo/top-view-of-rice-dish-with-beans-on-black-plate-37121072/
# Pexels : https://www.pexels.com/photo/corn-cereal-dish-on-white-plates-and-beige-tablecloth-5860587/
# Pexels : https://www.pexels.com/photo/grilled-tilapia-fillets-with-fresh-lime-wedges-30635698/
# Pexels : https://www.pexels.com/photo/fried-plantains-meal-on-pan-19781591/
# Wikimedia (Umuhiera, CC0 1.0) : https://commons.wikimedia.org/wiki/File:Fufu_with_groundnut_soup.jpg
# Pexels : https://www.pexels.com/photo/rice-and-meat-on-plate-on-table-21385827/
# Wikimedia (Zakaria Tunsung, CC0 1.0) : https://commons.wikimedia.org/wiki/File:Banku_and_groundnut_soup_01.jpg
# Pexels : https://www.pexels.com/photo/two-clear-drinking-glasses-with-filled-red-liquids-2672942/
# Pexels : https://www.pexels.com/photo/refreshing-lemon-ginger-cooler-in-tall-glass-35532831/

CATEGORIES = [
    "Cuisine béninoise",
    "Plats de riz",
    "Grillades & poissons",
    "Accompagnements",
    "Boissons locales",
]

MENUS = [
    ("Jollof au poulet braisé", 3500, "Riz jollof parfumé aux tomates et épices, servi avec du poulet braisé.", "Plats de riz", "jollof", True),
    ("Atassi béninois", 2500, "Alliance réconfortante de riz et de haricots, accompagnée d'une sauce tomate relevée.", "Cuisine béninoise", "atassi", True),
    ("Amiwo au poulet", 3000, "Pâte rouge de maïs aux épices, accompagnée de poulet et d'une sauce savoureuse.", "Cuisine béninoise", "amiwo", True),
    ("Tilapia braisé aux épices", 5000, "Tilapia grillé, relevé juste comme il faut et servi avec une garniture de saison.", "Grillades & poissons", "tilapia", True),
    ("Alloco et œuf", 1800, "Bananes plantain mûres, dorées et fondantes, servies avec un œuf et une sauce pimentée.", "Accompagnements", "alloco", False),
    ("Igname pilée, sauce arachide", 3500, "Igname pilée accompagnée d'une sauce onctueuse à l'arachide.", "Cuisine béninoise", "igname", False),
    ("Riz au gras au bœuf", 3000, "Riz mijoté aux légumes et aux épices, accompagné de bœuf tendre.", "Plats de riz", "riz_boeuf", False),
    ("Akassa, sauce tomate et poisson", 2800, "Akassa légèrement acidulée, sauce tomate maison et poisson assaisonné.", "Cuisine béninoise", "akassa", False),
    ("Jus de bissap maison", 800, "Infusion fraîche d'hibiscus, délicatement parfumée et servie bien fraîche.", "Boissons locales", "bissap", True),
    ("Jus de gingembre maison", 800, "Boisson fraîche au gingembre, avec une note citronnée et une belle touche de caractère.", "Boissons locales", "gingembre", False),
]


def local_engine():
    raw_url = (ENV.get("DATABASE_URL") or os.getenv("DATABASE_URL") or "").strip()
    if raw_url:
        parsed = urlparse(raw_url.replace("postgres://", "postgresql://", 1))
        host = parsed.hostname or ""
        if host not in {"localhost", "127.0.0.1", "::1"}:
            raise SystemExit("Arrêt : DATABASE_URL ne pointe pas vers localhost; aucune donnée n'a été écrite.")
        username = parsed.username or "postgres"
        database = parsed.path.lstrip("/")
        port = parsed.port or 5432
    else:
        host = (ENV.get("DATABASE_HOST") or "localhost").strip()
        if host not in {"localhost", "127.0.0.1", "::1"}:
            raise SystemExit("Arrêt : DATABASE_HOST ne pointe pas vers localhost; aucune donnée n'a été écrite.")
        username = (ENV.get("DATABASE_USER") or "postgres").strip()
        database = (ENV.get("DATABASE_NAME") or "").strip()
        port = int(ENV.get("DATABASE_PORT") or 5432)
    if database != "afriqfood":
        raise SystemExit(f"Arrêt : la base configurée est '{database}', pas 'afriqfood'. Aucune donnée n'a été écrite.")
    password = getpass.getpass(f"Mot de passe PostgreSQL local ({username}) : ")
    return create_engine(URL.create("postgresql+psycopg2", username=username, password=password, host=host, port=port, database=database), pool_pre_ping=True)


def download_photos():
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    for _, (filename, url) in PHOTOS.items():
        destination = PHOTO_DIR / filename
        if destination.exists() and destination.stat().st_size > 10_000:
            continue
        if not url:
            raise RuntimeError(f"Photo locale absente ou incomplète : {destination}")
        request = Request(url, headers={"User-Agent": "AfriqFood-local-seed/1.0"})
        with urlopen(request, timeout=30) as response:
            data = response.read()
        if len(data) < 10_000:
            raise RuntimeError(f"Téléchargement incomplet pour {filename}")
        destination.write_bytes(data)


def main():
    engine = local_engine()
    try:
        with engine.connect() as connection:
            inspector = inspect(connection)
            missing = [name for name in ("categories", "menus", "users", "footer_settings") if not inspector.has_table(name)]
            if missing:
                raise SystemExit("Tables absentes : " + ", ".join(missing) + ". Aucune donnée n'a été écrite.")
            before = {name: connection.exec_driver_sql(f'SELECT count(*) FROM "{name}"').scalar_one() for name in ("categories", "menus", "users", "footer_settings")}
        download_photos()
        added = {"categories": 0, "menus": 0, "users": 0, "footer_settings": 0}
        images_assigned = 0
        with Session(engine) as session:
            category_ids = {}
            for name in CATEGORIES:
                category = session.query(Category).filter(Category.name == name).one_or_none()
                if category is None:
                    category = Category(name=name)
                    session.add(category)
                    session.flush()
                    added["categories"] += 1
                category_ids[name] = category.id

            category_names = {category_id: name for name, category_id in category_ids.items()}
            for name, price, description, category_name, photo_key, favorite in MENUS:
                existing = session.query(Menu).filter(Menu.name == name, Menu.category_id == category_ids[category_name]).first()
                image_url = "/images/menus/" + PHOTOS[photo_key][0] if photo_key else None
                if existing:
                    # Remplit les images absentes et corrige les anciennes illustrations
                    # du script, tout en préservant une image personnalisée.
                    if photo_key and (not existing.image_url or Path(existing.image_url).name.startswith("afriqfood-")):
                        existing.image_url = image_url
                        images_assigned += 1
                    continue
                session.add(Menu(name=name, price=price, description=description, category_id=category_ids[category_name], image_url=image_url, is_favorite=favorite))
                added["menus"] += 1
                images_assigned += int(bool(image_url))

            # Couvre aussi les plats ajoutés manuellement dont la fiche n'a pas d'image.
            category_fallback = {
                "Cuisine béninoise": "igname",
                "Plats de riz": "jollof",
                "Grillades & poissons": "tilapia",
                "Accompagnements": "alloco",
                "Boissons locales": "bissap",
            }
            for menu in session.query(Menu).all():
                if not menu.image_url:
                    category_name = category_names.get(menu.category_id)
                    photo_key = category_fallback.get(category_name, "jollof")
                    menu.image_url = "/images/menus/" + PHOTOS[photo_key][0]
                    images_assigned += 1

            footer = session.query(FooterSettings).filter(FooterSettings.id == 1).one_or_none()
            copy = {
                "title": "AfriqFood — les saveurs africaines à portée de commande",
                "history_title": "La cuisine africaine au cœur de l'expérience",
                "history_content": "AfriqFood est une plateforme de commande et de livraison qui met en avant des plats inspirés des cuisines africaines. Les clients peuvent découvrir les menus, composer leur commande et suivre les étapes de livraison.",
                "restaurant_today_title": "Une expérience simple, du menu à la livraison",
                "restaurant_today_content": "La plateforme relie les clients, les équipes de préparation et les livreurs autour d'un parcours de commande clair. Le catalogue met à l'honneur des recettes béninoises et des classiques d'Afrique de l'Ouest.",
                "achievements_title": "Notre engagement",
                "achievements_content": "Valoriser les cuisines du continent, présenter les plats avec soin et rendre la commande plus fluide, de la découverte du menu jusqu'à la livraison.",
            }
            if footer is None:
                footer = FooterSettings(id=1, **copy)
                session.add(footer)
                added["footer_settings"] += 1
            else:
                for field, value in copy.items():
                    setattr(footer, field, value)
                # Retire uniquement les coordonnées fictives héritées des anciennes valeurs de démonstration.
                if footer.address == "123 Rue de la Gourmandise, Cotonou, Bénin": footer.address = None
                if footer.phone_number in {"+22997000000", "+229 97 00 00 00"}: footer.phone_number = None
                if footer.email == "contact@lytefood.com": footer.email = None

            # Comptes d'exemple clairement inactifs et sans privilèges; .invalid ne reçoit pas d'e-mail.
            for index in range(1, 4):
                email = f"demo.client.{index:02d}@example.invalid"
                if session.query(User).filter(User.email == email).first() is None:
                    session.add(User(email=email, hashed_password=PASSWORDS.hash(secrets.token_urlsafe(32)), is_active=False, is_livreur=False, is_admin=False, is_super_admin=False, first_name="Compte Démo", last_name="AfriqFood"))
                    added["users"] += 1
            session.commit()

        with engine.connect() as connection:
            after = {name: connection.exec_driver_sql(f'SELECT count(*) FROM "{name}"').scalar_one() for name in ("categories", "menus", "users", "footer_settings")}
        print("Préremplissage local terminé.")
        for name in before:
            print(f"{name}: {before[name]} → {after[name]} (ajoutées: {added[name]})")
        print(f"Images du catalogue ajoutées ou complétées : {images_assigned}.")
        print("Les 3 comptes demo sont inactifs, sans privilège et utilisent example.invalid.")
        print("Les tarifs sont des exemples en FCFA : vérifie-les avant de migrer ou publier le catalogue.")
        print("Photos téléchargées dans backend/static/images/menus; crédits/URLs sources Pexels : voir le commentaire PHOTOS de ce script.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
