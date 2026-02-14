from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    DATABASE_URL: str = 'postgresql+psycopg2://postgres:postgres@postgres:5432/hairproject'
    REDIS_URL: str = 'redis://redis:6379/0'

    S3_ENDPOINT: str = 'http://minio:9000'
    S3_BUCKET: str = 'hairproject'
    S3_ACCESS_KEY: str = 'minioadmin'
    S3_SECRET_KEY: str = 'minioadmin'

    AI_PROVIDER_API_KEY: str = ''
    APP_JWT_SECRET: str = 'change-me'
    PUBLIC_APP_URL: str = 'http://localhost:3000'

    MONTHLY_BASE_FEE: int = 30000
    SIGNUP_FEE_ONCE: int = 100000
    MONTHLY_CAP_DEFAULT_AMOUNT: int = 300000

    SEED_TENANT_NAME: str = 'Seed Salon'
    SEED_OWNER_EMAIL: str = 'owner@seed.salon'
    SEED_OWNER_PASSWORD: str = 'Passw0rd!'


settings = Settings()
