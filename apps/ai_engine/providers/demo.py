from apps.ai_engine.domain import (
    GenerationResult,
    GenerationStatus,
    ImageToImageRequest,
    TextToImageRequest,
)
from apps.ai_engine.providers.base import (
    ImageToImageProvider,
    TextToImageProvider,
)


class DemoProvider(TextToImageProvider, ImageToImageProvider):
    """Explicitly non-generative provider for local development and tests."""

    @property
    def name(self) -> str:
        return "mock-demo"

    def generate(self, request: TextToImageRequest) -> GenerationResult:
        _ = request
        return self._demo_result()

    def edit(self, request: ImageToImageRequest) -> GenerationResult:
        _ = request
        return self._demo_result()

    def _demo_result(self) -> GenerationResult:
        return GenerationResult(
            provider=self.name,
            status=GenerationStatus.DEMO,
            demo=True,
            message="دمو: هیچ تصویر واقعی تولید یا ویرایش نشده است.",
        )
