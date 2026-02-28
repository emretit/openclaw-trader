from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_prefix": "PM_"}

    # Polymarket API
    api_key: str = Field(description="Polymarket CLOB API key")
    api_secret: str = Field(description="Polymarket CLOB API secret")
    api_passphrase: str = Field(description="Polymarket CLOB API passphrase")
    private_key: str = Field(description="Wallet private key (trade-only, no withdrawal)")

    # Trading
    chain_id: int = Field(default=137, description="Polygon chain ID")
    max_position_size: float = Field(default=100.0, description="Max position size in USDC")
    min_spread: float = Field(default=0.02, description="Minimum spread to trade (2%)")
    max_markets: int = Field(default=10, description="Max concurrent markets")

    # Risk
    max_daily_loss: float = Field(default=50.0, description="Max daily loss in USDC")
    stop_loss_pct: float = Field(default=0.10, description="Stop loss percentage (10%)")

    # Bot
    poll_interval: int = Field(default=5, description="Market poll interval in seconds")
    dry_run: bool = Field(default=True, description="Dry run mode (no real trades)")
    log_level: str = Field(default="INFO", description="Log level")


settings = Settings()  # type: ignore[call-arg]
