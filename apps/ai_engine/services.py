from collections.abc import Callable
from typing import BinaryIO, NoReturn

from apps.ai_engine.domain import GeneratedImage, GenerationResult, GenerationStatus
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
        model_id: str | None = None,
        negative_prompt: str = "",
        size: str = "",
        quality: str = "",
        output_count: int = 1,
        on_status_change: StatusCallback | None = None,
    ) -> GenerationResult:
        request = validate_text_to_image_request(
            prompt,
            model_id=model_id,
            negative_prompt=negative_prompt,
            size=size,
            quality=quality,
            output_count=output_count,
        )
        if not isinstance(self._provider, TextToImageProvider):
            raise ProviderCapabilityUnavailable(
                "The selected provider does not support text-to-image."
            )
        return self._execute(
            lambda: self._provider.generate(request),
            on_status_change,
            request.output_count,
        )

    def image_to_image(
        self,
        prompt: str,
        image_file: BinaryIO | bytes | bytearray | memoryview,
        *,
        model_id: str | None = None,
        size: str = "",
        quality: str = "",
        output_count: int = 1,
        strength: float = 0.75,
        negative_prompt: str = "",
        on_status_change: StatusCallback | None = None,
    ) -> GenerationResult:
        request = validate_image_to_image_request(
            prompt,
            image_file,
            model_id=model_id,
            size=size,
            quality=quality,
            output_count=output_count,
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
            request.output_count,
        )

    @staticmethod
    def _execute(
        operation: Callable[[], GenerationResult],
        on_status_change: StatusCallback | None,
        expected_count: int,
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
                or result.images
            ):
                GenerationService._raise_invalid_result(on_status_change)
        elif result.status is GenerationStatus.SUCCEEDED:
            if (
                result.demo
                or len(result.images) != expected_count
                or any(
                    not isinstance(image, GeneratedImage)
                    or not isinstance(image.image_bytes, bytes)
                    or not image.image_bytes
                    or image.image_mime_type
                    not in {"image/jpeg", "image/png", "image/webp"}
                    for image in result.images
                )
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
