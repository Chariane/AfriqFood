from fastapi import HTTPException, status
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models import User, FooterSettings
from app.schemas import (
    FooterSettingsOut,
    FooterSettingsUpdate,
    AboutContentOut
)

# --- Gestion des utilisateurs super admin ---

def get_all_users(db: Session) -> List[User]:
    """Retourne la liste de tous les utilisateurs."""
    return db.query(User).all()

def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Récupère un utilisateur par son email."""
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """Retourne un utilisateur par son ID."""
    return db.query(User).filter(User.id == user_id).first()

def update_user_active_status(db: Session, user_id: int, is_active: bool) -> Optional[User]:
    """Active ou désactive le compte d'un utilisateur."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        return None
    db_user.is_active = is_active
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user_admin_status(db: Session, user_id: int, is_admin: bool) -> Optional[User]:
    """Accorde ou retire le rôle d'administrateur à un utilisateur."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        return None
    db_user.is_admin = is_admin
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user_super_admin_status(db: Session, user_id: int, is_super_admin: bool) -> Optional[User]:
    """Accorde ou retire le rôle de super administrateur à un utilisateur."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        return None
    db_user.is_super_admin = is_super_admin
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user_livreur_status(db: Session, user_id: int, is_livreur: bool) -> Optional[User]:
    """Accorde ou retire le rôle de livreur à un utilisateur."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        return None
    db_user.is_livreur = is_livreur
    db.commit()
    db.refresh(db_user)
    return db_user

# --- Gestion des paramètres Footer et À propos (réservé super admin) ---
class CRUDAppSettings:
    """
    Classe pour gérer les opérations CRUD de l'enregistrement singleton FooterSettings,
    qui contient les données du footer et de la page "À propos".
    """

    def _get_singleton_settings(self, db: Session):
        """Récupère l'enregistrement singleton FooterSettings."""
        settings_entry = db.query(FooterSettings).filter(FooterSettings.id == 1).first()
        if not settings_entry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Les paramètres de l'application (footer/about) n'ont pas été initialisés dans la base de données. Veuillez contacter un super administrateur."
            )
        return settings_entry

    def get_about_content(self, db: Session) -> AboutContentOut:
        """Récupère le contenu de la page 'À propos'."""
        settings_entry = self._get_singleton_settings(db)
        return AboutContentOut(
            id=settings_entry.id,
            title=settings_entry.title,
            history_title=settings_entry.history_title,
            history_content=settings_entry.history_content,
            restaurant_today_title=settings_entry.restaurant_today_title,
            restaurant_today_content=settings_entry.restaurant_today_content,
            achievements_title=settings_entry.achievements_title,
            achievements_content=settings_entry.achievements_content,
        )

    def update_about_content(self, db: Session, update_data: FooterSettingsUpdate) -> AboutContentOut:
        """Met à jour les champs de la page 'À propos' (super admin uniquement)."""
        settings_entry = self._get_singleton_settings(db)
        for field, value in update_data.model_dump(exclude_unset=True).items():
            setattr(settings_entry, field, value)
        db.add(settings_entry)
        db.commit()
        db.refresh(settings_entry)
        return AboutContentOut(
            id=settings_entry.id,
            title=settings_entry.title,
            history_title=settings_entry.history_title,
            history_content=settings_entry.history_content,
            restaurant_today_title=settings_entry.restaurant_today_title,
            restaurant_today_content=settings_entry.restaurant_today_content,
            achievements_title=settings_entry.achievements_title,
            achievements_content=settings_entry.achievements_content,
        )

    def get_footer_settings(self, db: Session) -> FooterSettingsOut:
        """Récupère les paramètres du footer."""
        settings_entry = self._get_singleton_settings(db)
        return FooterSettingsOut.model_validate(settings_entry)

    def update_footer_settings(self, db: Session, update_data: FooterSettingsUpdate) -> FooterSettingsOut:
        """Met à jour les champs du footer (super admin uniquement)."""
        settings_entry = self._get_singleton_settings(db)
        for field, value in update_data.model_dump(exclude_unset=True).items():
            setattr(settings_entry, field, value)
        db.add(settings_entry)
        db.commit()
        db.refresh(settings_entry)
        return FooterSettingsOut.model_validate(settings_entry)

    def initialize_footer_and_about_settings(self, db: Session):
        """Initialise ou récupère l'enregistrement singleton FooterSettings."""
        settings_entry = db.query(FooterSettings).filter(FooterSettings.id == 1).first()
        if not settings_entry:
            default_settings = FooterSettings(
                id=1,
                address=None,
                phone_number=None,
                email=None,
                title="AfriqFood — les saveurs africaines à portée de commande",
                history_title="Notre histoire",
                history_content="AfriqFood est une plateforme de commande et de livraison qui met en avant des plats inspirés des cuisines africaines et facilite le parcours entre la découverte du menu et la livraison.",
                restaurant_today_title="AfriqFood Aujourd'hui : Un Voyage Culinaire",
                restaurant_today_content="AfriqFood met en valeur des plats inspirés des cuisines africaines et simplifie le parcours de commande, de la découverte du menu jusqu'à la livraison.",
                achievements_title="Nos engagements",
                achievements_content="Notre engagement est de valoriser les cuisines africaines et de rendre la commande de repas simple et agréable.",
            )
            db.add(default_settings)
            db.commit()
            db.refresh(default_settings)
            return default_settings
        return settings_entry

# Instance à importer dans les routeurs super admin
crud_app_settings = CRUDAppSettings()