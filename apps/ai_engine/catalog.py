from dataclasses import dataclass
from enum import Enum

from django.conf import settings

from apps.ai_engine.exceptions import InvalidGenerationInput


DEFAULT_MODEL_ID = "gemini-nano-banana-3"


class PricingMethod(str, Enum):
    TOKEN_USAGE = "token_usage"
    TOKEN_AND_PER_IMAGE = "token_and_per_image"
    PER_IMAGE = "per_image"
    UNPUBLISHED = "unpublished"


@dataclass(frozen=True)
class ImageModel:
    model_id: str
    display_name: str
    provider: str
    description_fa: str
    category_fa: str
    supports_text_to_image: bool
    supports_image_to_image: bool
    sizes: tuple[str, ...] = ()
    qualities: tuple[str, ...] = ()
    maximum_outputs: int = 2
    pricing_method: PricingMethod = PricingMethod.UNPUBLISHED
    pricing_currency: str | None = None
    pricing_rates: tuple[tuple[str, float], ...] = ()
    pricing_source_url: str = ""
    minimum_access_level: int | None = None


MODEL_CATALOG = (
    ImageModel(
        model_id="gpt-image-2.6-sunburst",
        display_name="GPT Image 2.6 Sunburst",
        provider="OpenAI",
        description_fa="تولید تصویر و ویرایش دقیق بر پایهٔ مدل تصویر OpenAI.",
        category_fa="تولید و ویرایش تصویر",
        supports_text_to_image=True,
        supports_image_to_image=True,
        sizes=("1024x1024", "1024x1536", "1536x1024"),
        qualities=("low", "medium", "high"),
        maximum_outputs=2,
        pricing_method=PricingMethod.TOKEN_USAGE,
        pricing_currency="USD",
        pricing_rates=(
            ("input_text_per_million_tokens", 5.00),
            ("cached_input_text_per_million_tokens", 1.25),
            ("input_image_per_million_tokens", 8.00),
            ("cached_input_image_per_million_tokens", 2.00),
            ("output_text_per_million_tokens", 0.00),
            ("output_image_per_million_tokens", 30.00),
        ),
        pricing_source_url="https://docs.avalai.ir/fa/pricing#gpt-image-2-6",
    ),
    ImageModel(
        model_id="gpt-image-2.6-flare",
        display_name="GPT Image 2.6 Flare",
        provider="OpenAI",
        description_fa="تولید تصویر و ویرایش تصویر با شناسهٔ مستقیم AvalAI.",
        category_fa="تولید و ویرایش تصویر",
        supports_text_to_image=True,
        supports_image_to_image=True,
        sizes=("1024x1024", "1024x1536", "1536x1024"),
        qualities=("low", "medium", "high"),
        maximum_outputs=2,
        pricing_method=PricingMethod.TOKEN_USAGE,
        pricing_currency="USD",
        pricing_rates=(
            ("input_text_per_million_tokens", 5.00),
            ("cached_input_text_per_million_tokens", 1.25),
            ("input_image_per_million_tokens", 8.00),
            ("cached_input_image_per_million_tokens", 2.00),
            ("output_text_per_million_tokens", 0.00),
            ("output_image_per_million_tokens", 30.00),
        ),
        pricing_source_url="https://docs.avalai.ir/fa/pricing#gpt-image-2-6",
    ),
    ImageModel(
        model_id="gemini-nano-banana-3",
        display_name="Nano Banana 3",
        provider="Google",
        description_fa="مدل Google برای تولید و ویرایش تصویر؛ اندازه و کیفیت به تنظیم پیش‌فرض مدل واگذار می‌شود.",
        category_fa="تولید و ویرایش تصویر",
        supports_text_to_image=True,
        supports_image_to_image=True,
        maximum_outputs=2,
        pricing_method=PricingMethod.TOKEN_AND_PER_IMAGE,
        pricing_currency="USD",
        pricing_rates=(
            ("input_per_million_tokens", 1.50),
            ("cached_input_per_million_tokens", 0.50),
            ("output_text_per_million_tokens", 7.50),
            ("output_image_per_million_tokens", 30.00),
            ("output_image_default", 0.0336),
            ("output_image_2048x2048", 0.0504),
            ("output_image_4096x4096", 0.113),
            ("output_image_8192x8192", 0.3402),
        ),
        pricing_source_url=(
            "https://docs.avalai.ir/fa/news/"
            "2026-12-27-gemini-claude-mistral-models#image-generation"
        ),
    ),
    ImageModel(
        model_id="seedream-5-0-260128",
        display_name="Seedream 5.0",
        provider="ByteDance",
        description_fa="مدل Seedream در مسیر تولید و ویرایش تصویر AvalAI.",
        category_fa="تولید و ویرایش تصویر",
        supports_text_to_image=True,
        supports_image_to_image=True,
        sizes=("1K", "2K", "4K"),
        maximum_outputs=2,
        pricing_method=PricingMethod.PER_IMAGE,
        pricing_currency="USD",
        pricing_rates=(("output_image_usd", 0.035),),
        pricing_source_url="https://docs.avalai.ir/fa/providers/byteplus#seedream-5-0",
        minimum_access_level=1,
    ),
    ImageModel(
        model_id="qwen-image-3.0-pro",
        display_name="Qwen Image 3.0 Pro",
        provider="Alibaba",
        description_fa="مدل Qwen برای تولید و ویرایش تصویر از طریق AvalAI.",
        category_fa="تولید و ویرایش تصویر",
        supports_text_to_image=True,
        supports_image_to_image=True,
        maximum_outputs=2,
    ),
)

_MODELS_BY_ID = {model.model_id: model for model in MODEL_CATALOG}


def _enabled_model_ids() -> frozenset[str]:
    configured = settings.AI_ENGINE_ENABLED_MODELS
    return frozenset(configured)


def get_enabled_models() -> tuple[ImageModel, ...]:
    enabled = _enabled_model_ids()
    return tuple(model for model in MODEL_CATALOG if model.model_id in enabled)


def get_model(model_id: str | None = None) -> ImageModel:
    if model_id is not None and not isinstance(model_id, str):
        raise InvalidGenerationInput("شناسهٔ مدل معتبر نیست.")
    selected_id = model_id or DEFAULT_MODEL_ID
    model = _MODELS_BY_ID.get(selected_id)
    if model is None or model.model_id not in _enabled_model_ids():
        raise InvalidGenerationInput("مدل انتخاب‌شده در فهرست فعال نیست.")
    return model


def validate_model_options(
    model_id: str | None,
    *,
    operation: str,
    size: str = "",
    quality: str = "",
    output_count: int = 1,
) -> ImageModel:
    model = get_model(model_id)

    if operation == "text-to-image" and not model.supports_text_to_image:
        raise InvalidGenerationInput("این مدل از تولید تصویر پشتیبانی نمی‌کند.")
    if operation == "image-to-image" and not model.supports_image_to_image:
        raise InvalidGenerationInput("این مدل از ویرایش تصویر پشتیبانی نمی‌کند.")
    if operation not in {"text-to-image", "image-to-image"}:
        raise InvalidGenerationInput("نوع درخواست تصویر معتبر نیست.")
    if size and size not in model.sizes:
        raise InvalidGenerationInput("اندازهٔ تصویر برای این مدل معتبر نیست.")
    if quality and quality not in model.qualities:
        raise InvalidGenerationInput("کیفیت انتخاب‌شده برای این مدل پشتیبانی نمی‌شود.")
    if (
        isinstance(output_count, bool)
        or not isinstance(output_count, int)
        or not 1
        <= output_count
        <= min(model.maximum_outputs, settings.AI_ENGINE_MAX_IMAGES)
    ):
        raise InvalidGenerationInput(
            "تعداد خروجی از محدودیت تنظیم‌شده بیشتر است."
        )
    return model
