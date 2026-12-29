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
    negative_prompt: str = ""
    width: int = 1024
    height: int = 1024


@dataclass(frozen=True)
class ImageToImageRequest:
    prompt: str
    image_bytes: bytes
    image_mime_type: str
    strength: float = 0.75
    negative_prompt: str = ""


@dataclass(frozen=True)
class GenerationResult:
    provider: str
    status: GenerationStatus
    demo: bool
    message: str
    image_bytes: bytes | None = None
    image_mime_type: str | None = None
