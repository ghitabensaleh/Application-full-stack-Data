from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration lue dans l'environnement (12-factor). L'application refuse de démarrer si
    une variable obligatoire manque."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    test_database_url: str | None = None
    sql_echo: bool = False

    # Pas de valeur par défaut : sans JWT_SECRET, le backend refuse de démarrer.
    jwt_secret: str
    jwt_expire_minutes: int = 60


settings = Settings()
