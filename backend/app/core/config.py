# C:\Users\hp\Documents\AfriqFood\backend\app\core\config.py
import os
from dotenv import load_dotenv
from pydantic import EmailStr, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from passlib.context import CryptContext
import sys

# Charge les variables d'environnement depuis le fichier .env
load_dotenv()

# Contexte pour le hachage des mots de passe (gardé ici, c'est le bon endroit)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class Settings(BaseSettings):
    # Configure Pydantic pour lire les variables depuis le fichier .env
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Paramètres JWT pour l'authentification ---
    # Pydantic lira ces variables directement du .env grâce à BaseSettings
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- Configuration de la base de données PostgreSQL ---
    # Pydantic lira ces variables directement du .env
    DATABASE_URL: str | None = None
    DATABASE_HOST: str | None = None
    DATABASE_PORT: int | None = None
    DATABASE_NAME: str | None = None
    DATABASE_USER: str | None = None
    DATABASE_PASSWORD: str | None = None

    # --- Informations pour l'envoi d'e-mails ---
    EMAIL_HOST: str
    EMAIL_PORT: int
    EMAIL_USERNAME: EmailStr
    EMAIL_PASSWORD: str

    # --- Clés API FedaPay : optionnelles pour laisser l'API démarrer.
    # Seules les routes de paiement en ont besoin.
    FEDAPAY_PUBLIC_KEY: str | None = None
    FEDAPAY_SECRET_KEY: str | None = None
    FEDAPAY_API_BASE_URL: str = "https://sandbox-api.fedapay.com"

    @model_validator(mode="after")
    def build_database_url(self):
        """
        Accept a hosted PostgreSQL URL, or build one from the legacy local settings.
        """
        if self.DATABASE_URL:
            self.DATABASE_URL = self.DATABASE_URL.replace("postgres://", "postgresql://", 1)
            return self

        legacy_values = (
            self.DATABASE_USER,
            self.DATABASE_PASSWORD,
            self.DATABASE_HOST,
            self.DATABASE_PORT,
            self.DATABASE_NAME,
        )
        if all(value is not None for value in legacy_values):
            self.DATABASE_URL = (
                f"postgresql+psycopg2://{self.DATABASE_USER}:"
                f"{self.DATABASE_PASSWORD}@{self.DATABASE_HOST}:"
                f"{self.DATABASE_PORT}/{self.DATABASE_NAME}"
            )
            return self

        raise ValueError("Set DATABASE_URL or all DATABASE_HOST/PORT/NAME/USER/PASSWORD values.")

# Tente d'initialiser les paramètres de l'application
try:
    settings = Settings()
except ValidationError as e:
    print(f"Erreur de configuration de l'application: {e}")
    print("Veuillez vérifier que toutes les variables d'environnement requises sont définies dans votre fichier .env ou dans l'environnement système.")
    sys.exit(1)
