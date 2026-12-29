import base64
from binascii import Error as Base64DecodeError
from io import BytesIO
import ipaddress
from urllib.parse import urlsplit
import warnings

import httpx
from django.conf import settings
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenAI,
    OpenAIError,
    PermissionDeniedError,
    RateLimitError,
)
from PIL import Image, UnidentifiedImageError

from apps.ai_engine.credentials import get_required_api_key
from apps.ai_engine.domain import (
    GeneratedImage,
    GenerationResult,
    GenerationStatus,
    ImageToImageRequest,
    TextToImageRequest,
)
from apps.ai_engine.exceptions import (
    ModelUnavailableError,
    ProviderAccountError,
    ProviderAuthenticationError,
    ProviderOutputError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderTimeoutError,
)
from apps.ai_engine.providers.base import (
    ImageToImageProvider,
    TextToImageProvider,
)

AVALAI_BASE_URL = "https://api.avalai.ir/v1"
MAX_OUTPUT_PIXELS = 70_000_000
_OUTPUT_CHUNK_SIZE = 64 * 1024


class AvalAIProvider(TextToImageProvider, ImageToImageProvider):
    """OpenAI SDK adapter for AvalAI's documented Images API."""

    def __init__(self, *, client: OpenAI | None = None) -> None:
        self._client = client or OpenAI(
            api_key=get_required_api_key("AVALAI_API_KEY"),
            base_url=AVALAI_BASE_URL,
            timeout=self.timeout_seconds,
            max_retries=0,
        )

    @property
    def name(self) -> str:
        return "avalai"

    def generate(self, request: TextToImageRequest) -> GenerationResult:
        parameters: dict[str, object] = {
            "model": request.model_id,
            "prompt": request.prompt,
            "n": request.output_count,
        }
        self._add_supported_parameters(parameters, request.size, request.quality)
        response = self._call_api(self._client.images.generate, **parameters)
        return self._result_from_response(response)

    def edit(self, request: ImageToImageRequest) -> GenerationResult:
        parameters: dict[str, object] = {
            "model": request.model_id,
            "prompt": request.prompt,
            "n": request.output_count,
            "image": (
                f"source.{self._image_extension(request.image_mime_type)}",
                request.image_bytes,
                request.image_mime_type,
            ),
        }
        self._add_supported_parameters(parameters, request.size, request.quality)
        response = self._call_api(self._client.images.edit, **parameters)
        return self._result_from_response(response)

    @staticmethod
    def _add_supported_parameters(
        parameters: dict[str, object],
        size: str | None,
        quality: str | None,
    ) -> None:
        if size is not None:
            parameters["size"] = size
        if quality is not None:
            parameters["quality"] = quality

    @staticmethod
    def _image_extension(mime_type: str) -> str:
        return {
            "image/jpeg": "jpg",
            "image/png": "png",
            "image/webp": "webp",
        }[mime_type]

    def _call_api(self, operation, **parameters):
        try:
            return operation(**parameters)
        except APITimeoutError as exc:
            raise ProviderTimeoutError(
                "زمان انتظار AvalAI به پایان رسید؛ وضعیت درخواست در سرویس مشخص نیست."
            ) from exc
        except RateLimitError as exc:
            if self._error_code(exc) == "insufficient_quota":
                raise ProviderAccountError(
                    "اعتبار یا دسترسی مالی حساب AvalAI کافی نیست."
                ) from exc
            raise ProviderRateLimitError(
                "محدودیت درخواست AvalAI اعمال شد؛ کمی بعد دوباره تلاش کنید."
            ) from exc
        except AuthenticationError as exc:
            raise ProviderAuthenticationError(
                "کلید AvalAI معتبر نیست یا اجازهٔ دسترسی ندارد."
            ) from exc
        except (PermissionDeniedError, NotFoundError) as exc:
            raise ModelUnavailableError(
                "این مدل در AvalAI برای حساب فعلی در دسترس نیست."
            ) from exc
        except BadRequestError as exc:
            if self._error_code(exc) in {
                "model_not_found",
                "model_not_available",
                "unsupported_model",
            }:
                raise ModelUnavailableError(
                    "این مدل در AvalAI برای حساب فعلی در دسترس نیست."
                ) from exc
            raise ProviderRequestError(
                "AvalAI درخواست تصویر را نپذیرفت؛ تنظیمات مدل را بررسی کنید."
            ) from exc
        except APIStatusError as exc:
            if exc.status_code == 402 or self._error_code(exc) == "insufficient_quota":
                raise ProviderAccountError(
                    "اعتبار یا دسترسی مالی حساب AvalAI کافی نیست."
                ) from exc
            if exc.status_code == 429:
                raise ProviderRateLimitError(
                    "محدودیت درخواست AvalAI اعمال شد؛ کمی بعد دوباره تلاش کنید."
                ) from exc
            if exc.status_code in {403, 404}:
                raise ModelUnavailableError(
                    "این مدل در AvalAI برای حساب فعلی در دسترس نیست."
                ) from exc
            raise ProviderRequestError(
                "AvalAI نتوانست درخواست تصویر را تکمیل کند."
            ) from exc
        except APIConnectionError as exc:
            raise ProviderRequestError(
                "ارتباط امن با AvalAI برقرار نشد."
            ) from exc
        except OpenAIError as exc:
            raise ProviderRequestError(
                "خطای پیش‌بینی‌نشده‌ای در ارتباط با AvalAI رخ داد."
            ) from exc

    @staticmethod
    def _error_code(error: APIStatusError) -> str | None:
        code = getattr(error, "code", None)
        if isinstance(code, str):
            return code.lower()
        body = getattr(error, "body", None)
        if isinstance(body, dict):
            details = body.get("error")
            if isinstance(details, dict) and isinstance(details.get("code"), str):
                return details["code"].lower()
        return None

    def _result_from_response(
        self,
        response,
    ) -> GenerationResult:
        data = getattr(response, "data", None)
        if not isinstance(data, list) or not data:
            raise ProviderOutputError("AvalAI پاسخ تصویر معتبری برنگرداند.")

        images = []
        for item in data:
            b64_json = getattr(item, "b64_json", None)
            image_url = getattr(item, "url", None)
            if isinstance(b64_json, str) and b64_json:
                image_bytes = self._decode_image(b64_json)
            elif isinstance(image_url, str) and image_url:
                image_bytes = self._download_image(image_url)
            else:
                raise ProviderOutputError(
                    "AvalAI برای یکی از خروجی‌ها دادهٔ تصویر برنگرداند."
                )
            images.append(self._validate_generated_image(image_bytes))

        return GenerationResult(
            provider=self.name,
            status=GenerationStatus.SUCCEEDED,
            demo=False,
            message="تصویر با موفقیت تولید شد.",
            images=tuple(images),
        )

    @staticmethod
    def _decode_image(encoded: str) -> bytes:
        maximum_encoded_bytes = ((settings.AI_ENGINE_MAX_OUTPUT_BYTES + 2) // 3) * 4
        if len(encoded) > maximum_encoded_bytes:
            raise ProviderOutputError("حجم تصویر خروجی از حد مجاز بیشتر است.")
        try:
            image_bytes = base64.b64decode(encoded, validate=True)
        except (Base64DecodeError, ValueError) as exc:
            raise ProviderOutputError("خروجی Base64 تصویر معتبر نیست.") from exc
        if not image_bytes or len(image_bytes) > settings.AI_ENGINE_MAX_OUTPUT_BYTES:
            raise ProviderOutputError("حجم تصویر خروجی معتبر نیست.")
        return image_bytes

    @staticmethod
    def _download_image(image_url: str) -> bytes:
        try:
            parsed = urlsplit(image_url)
            hostname = parsed.hostname.lower() if parsed.hostname else ""
            port = parsed.port
        except ValueError as exc:
            raise ProviderOutputError("نشانی تصویر خروجی معتبر نیست.") from exc

        if (
            parsed.scheme != "https"
            or not hostname
            or parsed.username is not None
            or parsed.password is not None
            or port not in (None, 443)
            or hostname not in settings.AVALAI_IMAGE_ALLOWED_HOSTS
            or AvalAIProvider._is_ip_address(hostname)
        ):
            raise ProviderOutputError(
                "میزبان نشانی تصویر در فهرست امن دریافت خروجی نیست."
            )

        chunks = []
        total_bytes = 0
        try:
            with httpx.Client(
                timeout=settings.AI_ENGINE_TIMEOUT_SECONDS,
                follow_redirects=False,
                trust_env=False,
            ) as client:
                with client.stream("GET", image_url) as response:
                    response.raise_for_status()
                    content_length = response.headers.get("content-length")
                    if content_length and int(content_length) > settings.AI_ENGINE_MAX_OUTPUT_BYTES:
                        raise ProviderOutputError(
                            "حجم تصویر خروجی از حد مجاز بیشتر است."
                        )
                    for chunk in response.iter_bytes(_OUTPUT_CHUNK_SIZE):
                        total_bytes += len(chunk)
                        if total_bytes > settings.AI_ENGINE_MAX_OUTPUT_BYTES:
                            raise ProviderOutputError(
                                "حجم تصویر خروجی از حد مجاز بیشتر است."
                            )
                        chunks.append(chunk)
        except ProviderOutputError:
            raise
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderOutputError(
                "دریافت امن تصویر از نشانی AvalAI ناموفق بود."
            ) from exc
        return b"".join(chunks)

    @staticmethod
    def _is_ip_address(hostname: str) -> bool:
        try:
            ipaddress.ip_address(hostname)
        except ValueError:
            return False
        return True

    @staticmethod
    def _validate_generated_image(image_bytes: bytes) -> GeneratedImage:
        if not image_bytes or len(image_bytes) > settings.AI_ENGINE_MAX_OUTPUT_BYTES:
            raise ProviderOutputError("حجم تصویر خروجی معتبر نیست.")

        format_to_mime = {
            "JPEG": "image/jpeg",
            "PNG": "image/png",
            "WEBP": "image/webp",
        }
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(image_bytes)) as image:
                    image_format = image.format
                    width, height = image.size
                    if (
                        image_format not in format_to_mime
                        or width < 1
                        or height < 1
                        or width * height > MAX_OUTPUT_PIXELS
                    ):
                        raise ProviderOutputError(
                            "قالب یا ابعاد تصویر خروجی پشتیبانی نمی‌شود."
                        )
                    image.verify()
        except ProviderOutputError:
            raise
        except (
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
            UnidentifiedImageError,
            OSError,
            ValueError,
        ) as exc:
            raise ProviderOutputError(
                "فایل تصویر خروجی معتبر یا کامل نیست."
            ) from exc

        return GeneratedImage(
            image_bytes=image_bytes,
            image_mime_type=format_to_mime[image_format],
        )
