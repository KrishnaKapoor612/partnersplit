import os
from typing import Optional
from dotenv import load_dotenv
from flagsmith import Flagsmith

load_dotenv()

FLAG_KEY = "onboarding_flow"
CONVERSION_EVENT = "first_invoice_created"
DEFAULT_VARIANT = "self_serve"

_client: Optional[Flagsmith] = None


def get_flagsmith_client() -> Optional[Flagsmith]:
    """Lazily initialize the Flagsmith client with event tracking enabled."""
    global _client
    if _client is not None:
        return _client

    env_key = os.getenv("FLAGSMITH_ENVIRONMENT_KEY", "").strip()
    if not env_key or env_key == "ser.paste_your_server_side_key_here":
        return None

    _client = Flagsmith(
        environment_key=env_key,
        enable_events=True,
    )
    return _client


def is_flagsmith_configured() -> bool:
    return get_flagsmith_client() is not None


def get_onboarding_variant(visitor_id: str, partner_slug: str, channel: str) -> str:
    """
    Evaluate the multivariate `onboarding_flow` flag for an identified visitor.
    When `enable_events=True`, Flagsmith automatically records the exposure event.
    """
    client = get_flagsmith_client()
    if client is None:
        return DEFAULT_VARIANT

    traits = {
        "partner_slug": partner_slug,
        "partner_channel": channel,
    }

    try:
        # Use get_experiment_flag if available in SDK v6.3+, fallback to get_identity_flags
        if hasattr(client, "get_experiment_flag"):
            flag = client.get_experiment_flag(
                feature_name=FLAG_KEY,
                identifier=visitor_id,
                traits=traits,
            )
            value = flag.value if flag and flag.enabled else DEFAULT_VARIANT
        else:
            flags = client.get_identity_flags(identifier=visitor_id, traits=traits)
            value = flags.get_feature_value(FLAG_KEY) or DEFAULT_VARIANT

        if value in ("self_serve", "guided_wizard"):
            return str(value)
        return DEFAULT_VARIANT
    except Exception as exc:
        print(f"[Flagsmith] Error evaluating flag for {visitor_id}: {exc}")
        return DEFAULT_VARIANT


def track_first_invoice(visitor_id: str) -> bool:
    """Send the `first_invoice_created` conversion event to Flagsmith."""
    client = get_flagsmith_client()
    if client is None:
        return False

    try:
        if hasattr(client, "track_event"):
            client.track_event(
                event=CONVERSION_EVENT,
                identifier=visitor_id,
            )
            if hasattr(client, "flush_events"):
                client.flush_events()
            return True
        return False
    except Exception as exc:
        print(f"[Flagsmith] Error tracking event for {visitor_id}: {exc}")
        return False
