"""Safe EsonShopPH integration scaffold.

This module intentionally does not submit live orders. Enable fulfillment only
after EsonShopPH activates the reseller account and supplies the exact current
API signing specification, credentials, catalog IDs, and callback rules.
Never put API credentials in browser code or commit them to Git.
"""
from dataclasses import dataclass
import os


@dataclass(frozen=True)
class SupplierConfig:
    base_url: str
    api_key: str
    signing_secret: str
    live_enabled: bool

    @classmethod
    def from_env(cls):
        return cls(
            base_url=os.getenv("ESON_API_BASE_URL", "https://topup.esonshopph.com"),
            api_key=os.getenv("ESON_API_KEY", ""),
            signing_secret=os.getenv("ESON_SIGNING_SECRET", ""),
            live_enabled=os.getenv("ESON_LIVE_ENABLED", "false").lower() == "true",
        )

    def ready(self):
        return bool(self.api_key and self.signing_secret and self.live_enabled)


def supplier_status():
    """Safe status for admin diagnostics; never returns secret values."""
    cfg = SupplierConfig.from_env()
    if not cfg.live_enabled:
        return {"ready": False, "mode": "disabled", "message": "Live supplier orders are disabled."}
    if not cfg.api_key or not cfg.signing_secret:
        return {"ready": False, "mode": "incomplete", "message": "Supplier credentials are not configured."}
    return {"ready": False, "mode": "awaiting_verified_adapter",
            "message": "Credentials exist, but request signing and callback verification must be implemented from the supplier's current documentation."}


def submit_order(*, player_id: str, server_id: str, catalog_id: str, idempotency_key: str):
    """Fail closed until the provider contract is independently verified."""
    cfg = SupplierConfig.from_env()
    if not cfg.ready():
        raise RuntimeError("Supplier live ordering is disabled or credentials are missing.")
    if not all([player_id, server_id, catalog_id, idempotency_key]):
        raise ValueError("player_id, server_id, catalog_id and idempotency_key are required.")
    raise NotImplementedError(
        "Do not enable live ordering yet: implement exact EsonShopPH HMAC "
        "canonicalization, timestamp rules, response mapping and webhook "
        "signature verification from the activated reseller documentation."
    )
