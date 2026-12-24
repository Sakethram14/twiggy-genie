"""All configuration in one place. Every value can be overridden by an environment variable."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    # --- infrastructure ---
    database_url: str = "postgresql://twiggy:twiggy@localhost:5432/twiggy"
    # Vercel sets VERCEL_PROJECT_PRODUCTION_URL by itself (without https://).
    public_base_url: str = Field(
        "http://localhost:8000", validation_alias=AliasChoices("PUBLIC_BASE_URL", "VERCEL_PROJECT_PRODUCTION_URL")
    )
    # Extra browser origins allowed to call the API and /mcp, comma separated.
    allowed_origins: str = ""
    dataset_dir: Path = REPO_ROOT / "data" / "raw" / "twiggy_genie_v1"
    frontend_dist: Path = REPO_ROOT / "frontend" / "dist"

    # --- auth ---
    token_ttl_days: int = 45

    # --- commerce rules ---
    # "The system asks again above Rs 2,000": strictly greater than this value.
    second_confirmation_above_rupees: int = 2000
    confirmation_ttl_minutes: int = 10
    max_quantity_per_dish: int = 50
    # The dataset README says automated tests add D0001 (Bengaluru) by id, for users whose
    # city we cannot predict. So a cross-city cart is allowed with a loud warning by default.
    block_cross_city_orders: bool = False
    # `is_open` is the documented rule. `open_hours` is shown, and enforced only when this is on.
    enforce_open_hours: bool = False

    # --- delivery time model (assumptions, see docs/DECISIONS.md) ---
    road_detour_factor: float = 1.3
    rider_speed_kmph: float = 25.0

    # --- order simulator: seconds after placement at which each stage begins ---
    sim_accepted_s: int = 10
    sim_preparing_s: int = 60
    sim_out_for_delivery_s: int = 120
    sim_delivered_s: int = 210

    # --- Genie agent ---
    # Any OpenAI-compatible endpoint with tool calling: Gemini, Groq, OpenRouter, ...
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_s: float = 30.0
    # Prices are needed to report cost. Leave unset and cost is reported as unknown.
    llm_input_usd_per_mtok: float | None = None
    llm_output_usd_per_mtok: float | None = None
    agent_max_steps: int = 8
    # Set only to make Genie use an MCP server somewhere else. Empty means the one in this process.
    mcp_url: str = ""

    @field_validator("public_base_url")
    @classmethod
    def add_scheme(cls, url: str) -> str:
        return url if "://" in url else f"https://{url}"

    @property
    def sqlalchemy_url(self) -> str:
        """Hosted providers hand out postgres:// URLs; SQLAlchemy needs the driver named."""
        url = self.database_url
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url

    @property
    def origins(self) -> list[str]:
        extra = [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]
        local = ["http://localhost:*", "http://127.0.0.1:*"]
        return [self.public_base_url.rstrip("/"), *local, *extra]

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_base_url and self.llm_api_key and self.llm_model)


@lru_cache
def get_settings() -> Settings:
    return Settings()
