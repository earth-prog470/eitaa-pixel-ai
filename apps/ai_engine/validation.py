import math
import warnings
from io import BytesIO
from typing import BinaryIO

from PIL import Image, UnidentifiedImageError

from apps.ai_engine.catalog import validate_model_options
from apps.ai_engine.domain import ImageToImageRequest, TextToImageRequest
from apps.ai_engine.exceptions import InvalidGenerationInput

MAX_PROMPT_LENGTH = 2_000
MIN_IMAGE_DIMENSION = 64
MAX_IMAGE_DIMENSION = 2_048
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
ALLOWED_IMAGE_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
_READ_CHUNK_SIZE = 64 * 1024


def _validate_prompt(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise InvalidGenerationInput(f"{field_name} must be text.")
    prompt = value.strip()
    if not prompt:
        raise InvalidGenerationInput(f"{field_name} cannot be empty.")
    if len(prompt) > MAX_PROMPT_LENGTH:
        raise InvalidGenerationInput(
            f"{field_name} cannot exceed {MAX_PROMPT_LENGTH} characters."
        )
    return prompt


def _validate_optional_prompt(value: str) -> str:
    if not isinstance(value, str):
        raise InvalidGenerationInput("negative_prompt must be text.")
    prompt = value.strip()
    if len(prompt) > MAX_PROMPT_LENGTH:
        raise InvalidGenerationInput(
            f"negative_prompt cannot exceed {MAX_PROMPT_LENGTH} characters."
        )
    return prompt


def validate_text_to_image_request(
    prompt: str,
    *,
    model_id: str | None = None,
    negative_prompt: str = "",
    size: str = "",
    quality: str = "",
    output_count: int = 1,
) -> TextToImageRequest:
    model = validate_model_options(
        model_id,
        operation="text-to-image",
        size=size,
        quality=quality,
        output_count=output_count,
    )
    return TextToImageRequest(
        prompt=_validate_prompt(prompt, "prompt"),
        model_id=model.model_id,
        negative_prompt=_validate_optional_prompt(negative_prompt),
        size=size or None,
        quality=quality or None,
        output_count=output_count,
    )


def _read_image_bytes(image_file: BinaryIO | bytes | bytearray | memoryview) -> bytes:
    if isinstance(image_file, (bytes, bytearray, memoryview)):
        if len(image_file) > MAX_UPLOAD_BYTES:
            raise InvalidGenerationInput("Image file exceeds the 10 MB limit.")
        data = bytes(image_file)
        return data

    read = getattr(image_file, "read", None)
    if not callable(read):
        raise InvalidGenerationInput("Image input must be a readable file.")

    original_position = None
    try:
        original_position = image_file.tell()
        image_file.seek(0)
    except (AttributeError, OSError):
        original_position = None

    chunks: list[bytes] = []
    total_bytes = 0
    try:
        while True:
            chunk = read(min(_READ_CHUNK_SIZE, MAX_UPLOAD_BYTES + 1 - total_bytes))
            if not isinstance(chunk, bytes):
                raise InvalidGenerationInput("Image file must provide binary data.")
            if not chunk:
                break
            chunks.append(chunk)
            total_bytes += len(chunk)
            if total_bytes > MAX_UPLOAD_BYTES:
                raise InvalidGenerationInput("Image file exceeds the 10 MB limit.")
    except OSError as exc:
        raise InvalidGenerationInput("Image file could not be read.") from exc
    finally:
        if original_position is not None:
            image_file.seek(original_position)

    return b"".join(chunks)


def _validate_image(image_bytes: bytes) -> str:
    if not image_bytes:
        raise InvalidGenerationInput("Image file is empty.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(image_bytes)) as image:
                image_format = image.format
                width, height = image.size
                if image_format not in ALLOWED_IMAGE_FORMATS:
                    raise InvalidGenerationInput(
                        "Only JPEG, PNG, and WebP images are supported."
                    )
                if (
                    width < MIN_IMAGE_DIMENSION
                    or height < MIN_IMAGE_DIMENSION
                    or width > MAX_IMAGE_DIMENSION
                    or height > MAX_IMAGE_DIMENSION
                    or width * height > MAX_IMAGE_PIXELS
                ):
                    raise InvalidGenerationInput(
                        "Image dimensions exceed the supported limits."
                    )
                image.verify()
    except InvalidGenerationInput:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
        ValueError,
    ) as exc:
        raise InvalidGenerationInput(
            "Image file is invalid or could not be safely decoded."
        ) from exc

    return ALLOWED_IMAGE_FORMATS[image_format]


def validate_image_to_image_request(
    prompt: str,
    image_file: BinaryIO | bytes | bytearray | memoryview,
    *,
    model_id: str | None = None,
    size: str = "",
    quality: str = "",
    output_count: int = 1,
    strength: float = 0.75,
    negative_prompt: str = "",
) -> ImageToImageRequest:
    model = validate_model_options(
        model_id,
        operation="image-to-image",
        size=size,
        quality=quality,
        output_count=output_count,
    )
    if (
        isinstance(strength, bool)
        or not isinstance(strength, (int, float))
        or not math.isfinite(strength)
        or not 0 <= strength <= 1
    ):
        raise InvalidGenerationInput("strength must be a number between 0 and 1.")

    image_bytes = _read_image_bytes(image_file)
    image_mime_type = _validate_image(image_bytes)
    return ImageToImageRequest(
        prompt=_validate_prompt(prompt, "prompt"),
        image_bytes=image_bytes,
        image_mime_type=image_mime_type,
        model_id=model.model_id,
        size=size or None,
        quality=quality or None,
        output_count=output_count,
        strength=float(strength),
        negative_prompt=_validate_optional_prompt(negative_prompt),
    )
