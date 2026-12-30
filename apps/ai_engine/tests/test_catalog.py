from django.test import SimpleTestCase, override_settings

from apps.ai_engine.catalog import (
    DEFAULT_MODEL_ID,
    MODEL_CATALOG,
    PricingMethod,
    get_enabled_models,
    get_model,
    validate_model_options,
)
from apps.ai_engine.exceptions import InvalidGenerationInput


class ImageModelCatalogTests(SimpleTestCase):
    def test_catalog_contains_the_five_requested_exact_model_ids(self):
        self.assertEqual(
            {model.model_id for model in MODEL_CATALOG},
            {
                "gpt-image-2.6-sunburst",
                "gpt-image-2.6-flare",
                "gemini-nano-banana-3",
                "seedream-5-0-260128",
                "qwen-image-3.0-pro",
            },
        )

    def test_default_model_is_sunburst(self):
        self.assertEqual(DEFAULT_MODEL_ID, "gpt-image-2.6-sunburst")
        self.assertEqual(get_model().model_id, DEFAULT_MODEL_ID)

    def test_seedream_uses_documented_per_image_price_sizes_and_access_level(self):
        seedream = get_model("seedream-5-0-260128")
        self.assertEqual(seedream.sizes, ("1K", "2K", "4K"))
        self.assertEqual(seedream.minimum_access_level, 1)
        self.assertEqual(seedream.pricing_method, PricingMethod.PER_IMAGE)
        self.assertEqual(seedream.pricing_currency, "USD")
        self.assertEqual(
            dict(seedream.pricing_rates),
            {"output_image_usd": 0.035},
        )

    @override_settings(AI_ENGINE_ENABLED_MODELS=("gpt-image-2.6-flare",))
    def test_catalog_can_disable_models_with_environment_setting(self):
        self.assertEqual(
            [model.model_id for model in get_enabled_models()],
            ["gpt-image-2.6-flare"],
        )
        with self.assertRaises(InvalidGenerationInput):
            get_model("gpt-image-2.6-sunburst")

    def test_disabled_unknown_or_incompatible_model_is_rejected(self):
        with self.assertRaises(InvalidGenerationInput):
            get_model("arbitrary-model-from-request")

        with self.assertRaises(InvalidGenerationInput):
            validate_model_options(
                "gemini-nano-banana-3",
                operation="text-to-image",
                quality="high",
            )

    @override_settings(AI_ENGINE_MAX_IMAGES=1)
    def test_output_count_is_bounded_by_configuration(self):
        with self.assertRaises(InvalidGenerationInput):
            validate_model_options(
                DEFAULT_MODEL_ID,
                operation="text-to-image",
                output_count=2,
            )
