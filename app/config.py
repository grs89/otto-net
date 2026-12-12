from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # App Settings
    APP_NAME: str = "otto-net"
    LOG_LEVEL: str = "INFO"
    
    # NetFlow Collector
    NETFLOW_HOST: str = "0.0.0.0"
    NETFLOW_PORT: int = 2055
    QUEUE_MAXSIZE: int = 10000
    
    # Storage - PostgreSQL
    POSTGRES_DSN: str = "postgresql://otto:otto@localhost:5432/ottonet"
    STORAGE_BATCH_SIZE: int = 500
    STORAGE_RETRY_BACKOFF: int = 2
    STORAGE_FLUSH_INTERVAL: int = 5
    
    # Storage - ClickHouse
    CLICKHOUSE_HOST: str = "localhost"
    CLICKHOUSE_PORT: int = 9000
    CLICKHOUSE_USER: str = "otto"
    CLICKHOUSE_PASSWORD: str = "otto"
    CLICKHOUSE_DATABASE: str = "otto"
    
    # Enrichment
    GEOIP_DB_PATH: str = "/app/data/GeoLite2-City.mmdb"
    DNS_CACHE_TTL: int = 3600
    DNS_TIMEOUT: float = 2.0
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
