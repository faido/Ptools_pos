from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """
    Application settings and configuration management.
    Uses pydantic-settings to load values from environment variables or .env file.
    """
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # API Endpoints
    POSITIONS_API_URL: str = Field(
        default="https://data-api.polymarket.com/positions",
        description="Polymarket REST API for positions"
    )
    ACTIVITY_API_URL: str = Field(
        default="https://data-api.polymarket.com/activity",
        description="Polymarket REST API for user activity/profile"
    )
    SUBGRAPH_URL: str = Field(
        default="https://api.goldsky.com/api/public/project_cl6mb8i9h0003e201j6li0diw/subgraphs/fpmm-subgraph/0.0.1/gn",
        description="Goldsky GraphQL endpoint for on-chain data"
    )

    # Server Settings
    HOST: str = Field(default="0.0.0.0")
    PORT: int = Field(default=8000)
    RELOAD: bool = Field(default=True)

    # Logging
    LOG_FILE: str = Field(default="app.log")
    LOG_LEVEL: str = Field(default="INFO")

settings = Settings()
