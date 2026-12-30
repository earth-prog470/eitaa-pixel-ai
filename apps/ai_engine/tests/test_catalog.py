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

    def test_default_model_uses_the_documented_per_image_pricing_option(self):
        self.assertEqual(DEFAULT_MODEL_ID, "gemini-nano-banana-3")
        self.assertEqual(get_model().model_id, DEFAULT_MODEL_ID)
        self.assertEqual(
            get_model().pricing_method,
            PricingMethod.TOKEN_AND_PER_IMAGE,
        )

    def test_every_model_exposes_provider_options_and_pricing_method(self):
        for model in MODEL_CATALOG:
            with self.subTest(model=model.model_id):
                self.assertTrue(model.provider)
                self.assertIsInstance(model.sizes, tuple)
                self.assertIsInstance(model.qualities, tuple)
                self.assertIsInstance(model.pricing_method, PricingMethod)

    def test_only_officially_published_prices_are_in_catalog(self):
        priced_models = {
            model.model_id: model
            for model in MODEL_CATALOG
            if model.pricing_method is not PricingMethod.UNPUBLISHED
        }
        self.assertEqual(
            set(priced_models),
            {
                "gpt-image-2.6-sunburst",
                "gpt-image-2.6-flare",
                "gemini-nano-banana-3",
                "seedream-5-0-260128",
            },
        )
        for model in priced_models.values():
            self.assertEqual(model.pricing_currency, "USD")
            self.assertTrue(model.pricing_source_url.startswith("https://"))
            self.assertTrue(model.pricing_rates)

        for model in MODEL_CATALOG:
            if model.pricing_method is PricingMethod.UNPUBLISHED:
                with self.subTest(model=model.model_id):
                    self.assertIsNone(model.pricing_currency)
                    self.assertEqual(model.pricing_rates, ())
                    self.assertEqual(model.pricing_source_url, "")

    def test_documented_model_price_units_and_options_are_explicit(self):
        flare = get_model("gpt-image-2.6-flare")
        self.assertEqual(flare.provider, "OpenAI")
        self.assertEqual(
            dict(flare.pricing_rates)["output_image_per_million_tokens"],
            30.00,
        )
        self.assertEqual(
            flare.sizes,
            ("1024x1024", "1024x1536", "1536x1024"),
        )

        nano_banana = get_model()
        self.assertEqual(nano_banana.provider, "Google")
        self.assertEqual(nano_banana.sizes, ())
        self.assertEqual(nano_banana.qualities, ())
        self.assertEqual(
            dict(nano_banana.pricing_rates)["output_image_default"],
            0.0336,
        )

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
