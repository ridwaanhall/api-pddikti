from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import AfterValidator, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


BaseUrl = Annotated[str, AfterValidator(lambda url: url.rstrip("/"))]
NO_SECRET = SecretStr("")


class Settings(BaseSettings):
    """Runtime configuration, read from the environment and the local `.env` file.

    No upstream, deployment, or third-party host is hardcoded. A blank variable means "use
    the default", and a blank host disables the feature that needs it. `GET /api/` reports
    which upstreams a running deployment has. `.env.example` documents every variable.
    """

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_ignore_empty=True,
        extra="ignore",
    )

    # Branding
    brand_name: str = "Sivitas API"
    brand_owner: str = "RoneAI"
    maintainer: str = "ridwaanhall"
    brand_tagline: str = "Structured access to Indonesian higher-education data."
    data_source_name: str = "PDDikti"
    credit_line: str = ""
    disclaimer: str = ""

    # Primary upstream
    upstream_origin: BaseUrl = ""
    upstream_base_url: BaseUrl = ""
    upstream_decrypt_url: str = ""
    upstream_routes_key: SecretStr = NO_SECRET
    upstream_impersonate: str = "chrome"
    upstream_cookie: SecretStr = NO_SECRET

    # Open statistics portal: institutions, study programs and national totals
    open_data_base_url: BaseUrl = ""

    # Optional authenticated fallback upstream: each header name is paired with its value
    ridwaanhall_main_api: BaseUrl = ""
    ridwaanhall_api_x: str = ""
    ridwaanhall_api_key: SecretStr = NO_SECRET
    ridwaanhall_x: str = ""
    ridwaanhall_key: SecretStr = NO_SECRET
    ridwaanhall_hash_x: str = ""
    ridwaanhall_hash_key: SecretStr = NO_SECRET

    # Public IP lookup, used only when the caller's own IP is not routable
    ip_lookup_url: str = ""
    ip_cache_ttl: int = 3600

    # This service
    debug: bool = False
    api_availability: bool = False
    api_version: str = "5.0.0"
    last_update: str = "2026-08-29T00:00:00+07:00"
    api_timeout: int = 10
    decrypt_timeout: int | None = None
    public_base_url: BaseUrl = ""
    alternative_base_url: BaseUrl = ""
    alternative_name: str = "High Availability Endpoint"

    # Support links and web chrome
    support_email: str = ""
    support_chat_url: str = ""
    support_contact_url: str = ""
    favicon_url: str = ""
    analytics_id: str = ""

    @property
    def required_credit_line(self) -> str:
        return self.credit_line or (
            f"Powered by {self.brand_name}, data sourced from {self.data_source_name}, "
            f"maintained by {self.maintainer} / {self.brand_owner}"
        )

    @property
    def disclaimer_text(self) -> str:
        return self.disclaimer or (
            f"{self.brand_name} is an independent, community-maintained project. It is "
            f"not affiliated with, endorsed by, sponsored by, or operated by "
            f"{self.data_source_name} or any government body. It reads publicly "
            f"available higher-education data and re-serves it in a structured form; the "
            f"underlying data belongs to its original publisher and all rights remain "
            f"with them. Data is provided as-is, with no warranty of accuracy, "
            f"completeness, or availability -- verify anything consequential against the "
            f"official source before relying on it."
        )

    @property
    def support_links(self) -> dict[str, str]:
        """Only the support channels that are configured."""
        links = {
            "live_chat": self.support_chat_url,
            "email": self.support_email,
            "contact_form": self.support_contact_url,
        }
        return {key: value for key, value in links.items() if value}

    @property
    def alternative_endpoints(self) -> list[dict[str, str]]:
        if not self.alternative_base_url:
            return []
        return [
            {
                "name": self.alternative_name,
                "url": self.alternative_base_url,
                "description": (
                    "Alternative endpoint designed to remain available during high "
                    "traffic periods."
                ),
            }
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
