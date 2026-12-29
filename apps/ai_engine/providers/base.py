from abc import ABC, abstractmethod

from django.conf import settings

from apps.ai_engine.domain import (
    GenerationResult,
    ImageToImageRequest,
    TextToImageRequest,
)


class AIProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Stable, non-secret provider identifier."""

    @property
    def timeout_seconds(self) -> int:
        """Network adapters must enforce this timeout in their HTTP client."""
        return settings.AI_ENGINE_TIMEOUT_SECONDS


class TextToImageProvider(AIProvider):
    @abstractmethod
    def generate(self, request: TextToImageRequest) -> GenerationResult:
        """Generate an image from a validated text prompt."""


class ImageToImageProvider(AIProvider):
    @abstractmethod
    def edit(self, request: ImageToImageRequest) -> GenerationResult:
        """Transform a validated source image using a text prompt."""
