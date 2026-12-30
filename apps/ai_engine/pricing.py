
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings

from apps.ai_engine.catalog import PricingMethod, get_model
from apps.ai_engine.exceptions import InvalidGenerationInput


@dataclass(frozen=True)
class PriceEstimate:
    model_id: str
    currency: str
    unit_price: Decimal
    output_count: int
    total_price: Decimal
    total_price_irr: Decimal
    total_price_toman: Decimal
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
            "هزینه این مدل به‌صورت ثابت و قطعی قابل محاسبه نیست."
        )

    rates = dict(model.pricing_rates)
    raw_price = rates.get("output_image_usd")

    if raw_price is None:
        raise InvalidGenerationInput(
            "قیمت معتبر برای این مدل ثبت نشده است."
        )

    unit_price = Decimal(str(raw_price))
    total_price = unit_price * output_count

    usd_to_irr = Decimal(str(settings.USD_TO_IRR))

    if usd_to_irr <= 0:
        raise InvalidGenerationInput("نرخ تبدیل دلار معتبر نیست.")

    if unit_price <= 0 or not model.pricing_currency:
        raise InvalidGenerationInput("اطلاعات قیمت مدل معتبر نیست.")

    total_price_irr = (
        total_price * usd_to_irr
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

    total_price_toman = (
        total_price_irr / Decimal("10")
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

    return PriceEstimate(
        model_id=model.model_id,
        currency=model.pricing_currency,
        unit_price=unit_price,
        output_count=output_count,
        total_price=total_price,
        total_price_irr=total_price_irr,
        total_price_toman=total_price_toman,
        source_url=model.pricing_source_url,
    )
