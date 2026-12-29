from collections.abc import Callable
from typing import BinaryIO, NoReturn

from apps.ai_engine.domain import GenerationResult, GenerationStatus
from apps.ai_engine.exceptions import (
    AIEngineError,
    ProviderCapabilityUnavailable,
    ProviderRequestError,
    ProviderTimeoutError,
)
from apps.ai_engine.providers.base import (
    ImageToImageProvider,
    TextToImageProvider,
)
from apps.ai_engine.providers.registry import get_provider
from apps.ai_engine.validation import (
    validate_image_to_image_request,
    validate_text_to_image_request,
)

StatusCallback = Callable[[GenerationStatus], None]


class GenerationService:
    """Validate inputs and orchestrate a selected provider without UI coupling."""

    def __init__(self, provider: object | None = None) -> None:
        self._provider = provider if provider is not None else get_provider()

    def text_to_image(
        self,
        prompt: str,
        *,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 1024,
        on_status_change: StatusCallback | None = None,
    ) -> GenerationResult:
        request = validate_text_to_image_request(
            prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
        )
        if not isinstance(self._provider, TextToImageProvider):
            raise ProviderCapabilityUnavailable(
                "The selected provider does not support text-to-image."
            )
        return self._execute(
            lambda: self._provider.generate(request),
            on_status_change,
        )

    def image_to_image(
        self,
        prompt: str,
        image_file: BinaryIO | bytes | bytearray | memoryview,
        *,
        strength: float = 0.75,
        negative_prompt: str = "",
        on_status_change: StatusCallback | None = None,
    ) -> GenerationResult:
        request = validate_image_to_image_request(
            prompt,
            image_file,
            strength=strength,
            negative_prompt=negative_prompt,
        )
        if not isinstance(self._provider, ImageToImageProvider):
            raise ProviderCapabilityUnavailable(
                "The selected provider does not support image-to-image."
            )
        return self._execute(
            lambda: self._provider.edit(request),
            on_status_change,
        )

    @staticmethod
    def _execute(
        operation: Callable[[], GenerationResult],
        on_status_change: StatusCallback | None,
    ) -> GenerationResult:
        if on_status_change is not None:
            on_status_change(GenerationStatus.PROCESSING)

        try:
            result = operation()
        except TimeoutError as exc:
            if on_status_change is not None:
                on_status_change(GenerationStatus.FAILED)
            raise ProviderTimeoutError(
                "The image provider did not respond before the configured timeout."
            ) from exc
        except AIEngineError:
            if on_status_change is not None:
                on_status_change(GenerationStatus.FAILED)
            raise

        if not isinstance(result, GenerationResult):
            GenerationService._raise_invalid_result(on_status_change)
        if not isinstance(result.provider, str) or not result.provider.strip():
            GenerationService._raise_invalid_result(on_status_change)
        if not isinstance(result.message, str) or not result.message.strip():
            GenerationService._raise_invalid_result(on_status_change)
        if result.status is GenerationStatus.DEMO:
            if (
                not result.demo
                or result.image_bytes is not None
                or result.image_mime_type is not None
            ):
                GenerationService._raise_invalid_result(on_status_change)
        elif result.status is GenerationStatus.SUCCEEDED:
            if (
                result.demo
                or not isinstance(result.image_bytes, bytes)
                or not result.image_bytes
                or result.image_mime_type
                not in {"image/jpeg", "image/png", "image/webp"}
            ):
                GenerationService._raise_invalid_result(on_status_change)
        else:
            GenerationService._raise_invalid_result(on_status_change)

        if on_status_change is not None:
            on_status_change(result.status)
        return result

    @staticmethod
    def _raise_invalid_result(
        on_status_change: StatusCallback | None,
    ) -> NoReturn:
        if on_status_change is not None:
            on_status_change(GenerationStatus.FAILED)
        raise ProviderRequestError(
            "The image provider returned an invalid generation result."
        )
