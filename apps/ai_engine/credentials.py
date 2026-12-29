import os
import re

from apps.ai_engine.exceptions import MissingProviderAPIKey

_ENVIRONMENT_VARIABLE_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")


def get_required_api_key(environment_variable: str = "AI_ENGINE_API_KEY") -> str:
    """Read a provider key from the process environment without exposing it."""
    if not _ENVIRONMENT_VARIABLE_PATTERN.fullmatch(environment_variable):
        raise ValueError("Provider API key environment variable name is invalid.")

    api_key = os.environ.get(environment_variable, "").strip()
    if not api_key:
        raise MissingProviderAPIKey(
            f"Set {environment_variable} in the local .env or deployment environment."
        )
    return api_key
