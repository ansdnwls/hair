from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    DATABASE_URL: str = 'postgresql+psycopg2://postgres:postgres@postgres:5432/hairproject'
    REDIS_URL: str = 'redis://redis:6379/0'

    S3_ENDPOINT: str = 'http://minio:9000'
    S3_BUCKET: str = 'hairproject'
    S3_ACCESS_KEY: str = 'minioadmin'
    S3_SECRET_KEY: str = 'minioadmin'

    AI_PROVIDER_API_KEY: str = ''
    AI_PROVIDER_API_KEY_FILE: str = ''
    AI_PROVIDER_MODE: str = 'mock'
    AI_PROVIDER_BASE_URL: str = ''
    AI_PROVIDER_HEALTH_ENDPOINT: str = '/health'
    AI_PROVIDER_HAIR_ENDPOINT: str = '/v1/generate/hair-grid'
    AI_PROVIDER_COLOR_ENDPOINT: str = '/v1/generate/color-grid'
    AI_PROVIDER_AUTH_HEADER: str = 'Authorization'
    AI_PROVIDER_AUTH_PREFIX: str = 'Bearer'
    AI_PROVIDER_TIMEOUT_SECONDS: int = 180
    APP_JWT_SECRET: str = 'change-me'
    PUBLIC_APP_URL: str = 'http://localhost:3000'

    MONTHLY_BASE_FEE: int = 30000
    SIGNUP_FEE_ONCE: int = 100000
    MONTHLY_CAP_DEFAULT_AMOUNT: int = 300000

    SEED_TENANT_NAME: str = 'Seed Salon'
    SEED_OWNER_EMAIL: str = 'owner@seed.salon'
    SEED_OWNER_PASSWORD: str = 'Passw0rd!'

    def get_ai_provider_api_key(self) -> str:
        # Secret-file first: supports Docker/K8s secret mounts (e.g. /run/secrets/*)
        if self.AI_PROVIDER_API_KEY_FILE:
            try:
                key = Path(self.AI_PROVIDER_API_KEY_FILE).read_text(encoding='utf-8').strip()
                if key:
                    return key
            except Exception:
                return ''
        return (self.AI_PROVIDER_API_KEY or '').strip()


settings = Settings()
