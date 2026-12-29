from collections.abc import Callable
import re

from django.conf import settings

from apps.ai_engine.exceptions import ProviderNotConfigured
from apps.ai_engine.providers.base import AIProvider
from apps.ai_engine.providers.avalai import AvalAIProvider
from apps.ai_engine.providers.demo import DemoProvider

_PROVIDER_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_-]*$")
_PROVIDER_FACTORIES: dict[str, Callable[[], AIProvider]] = {
    "mock": DemoProvider,
    "avalai": AvalAIProvider,
}


def register_provider(name: str, factory: Callable[[], AIProvider]) -> None:
    """Register a provider factory during application startup."""
    if not isinstance(name, str) or not _PROVIDER_NAME_PATTERN.fullmatch(name):
        raise ValueError("Provider name must be a lowercase identifier.")
    if name in _PROVIDER_FACTORIES:
        raise ValueError(f"Provider '{name}' is already registered.")
    if not callable(factory):
        raise TypeError("Provider factory must be callable.")
    _PROVIDER_FACTORIES[name] = factory


def get_provider(name: str | None = None) -> AIProvider:
    selected_name = (name or settings.AI_ENGINE_PROVIDER).strip().lower()
    factory = _PROVIDER_FACTORIES.get(selected_name)
    if factory is None:
        available = ", ".join(sorted(_PROVIDER_FACTORIES))
        raise ProviderNotConfigured(
            f"Provider '{selected_name}' is not registered. Available: {available}."
        )

    provider = factory()
    if not isinstance(provider, AIProvider):
        raise TypeError(f"Provider factory '{selected_name}' returned an invalid provider.")
    return provider
