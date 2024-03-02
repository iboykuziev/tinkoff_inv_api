from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    tinkoff_token: str = ""
    redis_url: str = "redis://localhost:6379"
    cache_ttl_quotes: int = 10
    cache_ttl_instruments: int = 3600
    cache_ttl_candles: int = 60

    class Config:
        env_file = ".env"


settings = Settings()
