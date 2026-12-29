from dataclasses import dataclass
from enum import Enum


class GenerationStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    DEMO = "demo"
    FAILED = "failed"


@dataclass(frozen=True)
class TextToImageRequest:
    prompt: str
    model_id: str
    negative_prompt: str = ""
    size: str | None = None
    quality: str | None = None
    output_count: int = 1


@dataclass(frozen=True)
class ImageToImageRequest:
    prompt: str
    image_bytes: bytes
    image_mime_type: str
    model_id: str
    size: str | None = None
    quality: str | None = None
    output_count: int = 1
    strength: float = 0.75
    negative_prompt: str = ""


@dataclass(frozen=True)
class GeneratedImage:
    image_bytes: bytes
    image_mime_type: str


@dataclass(frozen=True)
class GenerationResult:
    provider: str
    status: GenerationStatus
    demo: bool
    message: str
    images: tuple[GeneratedImage, ...] = ()

    @property
    def image_bytes(self) -> bytes | None:
        if len(self.images) == 1:
            return self.images[0].image_bytes
        return None

    @property
    def image_mime_type(self) -> str | None:
        if len(self.images) == 1:
            return self.images[0].image_mime_type
        return None
