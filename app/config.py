from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5435/media_gallery"
    DATABASE_URL_SYNC: str = "postgresql://postgres:password@localhost:5435/media_gallery"
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_NAME: str = "media-gallery"
    
    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379

    # For Docker networking if running inside container, but we are running locally accessing localhost
    
    class Config:
        env_file = ".env"

settings = Settings()
