
from dataclasses import dataclass
from decimal import Decimal

from apps.ai_engine.catalog import PricingMethod, get_model
from apps.ai_engine.exceptions import InvalidGenerationInput


@dataclass(frozen=True)
class PriceEstimate:
    model_id: str
    currency: str
    unit_price: Decimal
    output_count: int
    total_price: Decimal
    source_url: str


def estimate_image_cost(
    model_id: str,
    output_count: int = 1,
) -> PriceEstimate:
    model = get_model(model_id)

    if (
        isinstance(output_count, bool)
        or not isinstance(output_count, int)
        or not 1 <= output_count <= model.maximum_outputs
    ):
        raise InvalidGenerationInput("تعداد تصاویر معتبر نیست.")

    if model.pricing_method is not PricingMethod.PER_IMAGE:
        raise InvalidGenerationInput(
            "هزینه هر تصویر این مدل به‌صورت ثابت و قطعی قابل محاسبه نیست."
        )

    rates = dict(model.pricing_rates)
    raw_price = rates.get("output_image_usd")

    if raw_price is None:
        raise InvalidGenerationInput(
            "قیمت معتبر برای این مدل ثبت نشده است."
        )

    unit_price = Decimal(str(raw_price))
    total_price = unit_price * output_count

    if unit_price <= 0 or not model.pricing_currency:
        raise InvalidGenerationInput("اطلاعات قیمت مدل معتبر نیست.")

    return PriceEstimate(
        model_id=model.model_id,
        currency=model.pricing_currency,
        unit_price=unit_price,
        output_count=output_count,
        total_price=total_price,
        source_url=model.pricing_source_url,
    )
