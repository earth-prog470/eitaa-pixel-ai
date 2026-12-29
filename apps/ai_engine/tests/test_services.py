from io import BytesIO
from unittest.mock import patch

from PIL import Image
from django.test import SimpleTestCase, override_settings

from apps.ai_engine.domain import GenerationResult, GenerationStatus
from apps.ai_engine.exceptions import (
    InvalidGenerationInput,
    ProviderRequestError,
    ProviderTimeoutError,
)
from apps.ai_engine.providers.demo import DemoProvider
from apps.ai_engine.providers.registry import get_provider, register_provider
from apps.ai_engine.services import GenerationService


def make_png():
    stream = BytesIO()
    Image.new("RGB", (64, 64), color="blue").save(stream, format="PNG")
    stream.seek(0)
    return stream


class TimeoutTextProvider(DemoProvider):
    def generate(self, request):
        if request.prompt != "یک تصویر":
            raise AssertionError("The provider received an unexpected prompt.")
        raise TimeoutError("transport details must not escape")


class InvalidResultProvider(DemoProvider):
    def generate(self, request):
        _ = request
        return GenerationResult(
            provider=self.name,
            status=GenerationStatus.SUCCEEDED,
            demo=False,
            message="",
        )


class GenerationServiceTests(SimpleTestCase):
    def test_demo_text_to_image_is_explicitly_not_generated(self):
        statuses = []
        result = GenerationService(provider=DemoProvider()).text_to_image(
            "یک منظره",
            on_status_change=statuses.append,
        )

        self.assertEqual(result.status, GenerationStatus.DEMO)
        self.assertTrue(result.demo)
        self.assertIsNone(result.image_bytes)
        self.assertIn("هیچ تصویر واقعی", result.message)
        self.assertEqual(
            statuses,
            [GenerationStatus.PROCESSING, GenerationStatus.DEMO],
        )

    def test_demo_image_to_image_uses_validated_input_and_stays_demo(self):
        result = GenerationService(provider=DemoProvider()).image_to_image(
            "ویرایش",
            make_png(),
        )

        self.assertEqual(result.status, GenerationStatus.DEMO)
        self.assertTrue(result.demo)
        self.assertIsNone(result.image_bytes)

    def test_invalid_input_does_not_call_provider_or_mark_processing(self):
        statuses = []

        with self.assertRaises(InvalidGenerationInput):
            GenerationService(provider=DemoProvider()).text_to_image(
                " ",
                on_status_change=statuses.append,
            )

        self.assertEqual(statuses, [])

    def test_timeout_is_normalized_and_marks_job_failed(self):
        statuses = []

        with self.assertRaises(ProviderTimeoutError) as caught:
            GenerationService(provider=TimeoutTextProvider()).text_to_image(
                "یک تصویر",
                on_status_change=statuses.append,
            )

        self.assertEqual(caught.exception.code, "provider_timeout")
        self.assertNotIn("transport details", str(caught.exception))
        self.assertEqual(
            statuses,
            [GenerationStatus.PROCESSING, GenerationStatus.FAILED],
        )

    def test_invalid_provider_result_is_rejected_and_marked_failed(self):
        statuses = []

        with self.assertRaises(ProviderRequestError):
            GenerationService(provider=InvalidResultProvider()).text_to_image(
                "یک تصویر",
                on_status_change=statuses.append,
            )

        self.assertEqual(
            statuses,
            [GenerationStatus.PROCESSING, GenerationStatus.FAILED],
        )

    @override_settings(AI_ENGINE_PROVIDER="mock")
    def test_provider_selection_defaults_to_non_generative_demo(self):
        provider = get_provider()

        self.assertIsInstance(provider, DemoProvider)
        self.assertEqual(provider.name, "mock-demo")

    @override_settings(AI_ENGINE_PROVIDER="unconfigured")
    def test_unknown_provider_selection_fails_explicitly(self):
        from apps.ai_engine.exceptions import ProviderNotConfigured

        with self.assertRaises(ProviderNotConfigured):
            get_provider()

    def test_registered_provider_can_be_selected_by_identifier(self):
        with patch.dict(
            "apps.ai_engine.providers.registry._PROVIDER_FACTORIES",
            {"mock": DemoProvider},
            clear=True,
        ):
            register_provider("test-provider", DemoProvider)

            provider = get_provider("test-provider")

        self.assertIsInstance(provider, DemoProvider)
