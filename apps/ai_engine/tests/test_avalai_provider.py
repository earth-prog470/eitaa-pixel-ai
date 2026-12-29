import base64
from io import BytesIO
import json
from unittest.mock import patch

import httpx
from PIL import Image
from django.test import SimpleTestCase
from openai import OpenAI

from apps.ai_engine.domain import (
    GenerationStatus,
    ImageToImageRequest,
    TextToImageRequest,
)
from apps.ai_engine.exceptions import (
    ModelUnavailableError,
    ProviderAccountError,
    ProviderOutputError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)
from apps.ai_engine.providers.avalai import AvalAIProvider


def make_png():
    stream = BytesIO()
    Image.new("RGB", (64, 64), color="red").save(stream, format="PNG")
    return stream.getvalue()


class AvalAIProviderTests(SimpleTestCase):
    def setUp(self):
        self.image_bytes = make_png()
        self.image_base64 = base64.b64encode(self.image_bytes).decode("ascii")
        self.requests = []

    def provider_for(self, handler):
        transport = httpx.MockTransport(handler)
        http_client = httpx.Client(transport=transport)
        client = OpenAI(
            api_key="unit-test-key",
            base_url="https://api.avalai.ir/v1",
            http_client=http_client,
            max_retries=0,
        )
        self.addCleanup(client.close)
        return AvalAIProvider(client=client)

    def image_response(self, request=None):
        return httpx.Response(
            200,
            json={
                "created": 1,
                "data": [{"b64_json": self.image_base64}],
            },
            request=request,
        )

    def test_text_generation_uses_mock_api_and_model_specific_options(self):
        def handler(request):
            self.requests.append(request)
            return self.image_response(request)

        provider = self.provider_for(handler)
        result = provider.generate(
            TextToImageRequest(
                model_id="gpt-image-2.6-sunburst",
                prompt="یک منظره",
                size="1024x1536",
                quality="high",
                output_count=1,
            )
        )

        payload = json.loads(self.requests[0].read())
        self.assertEqual(self.requests[0].url.path, "/v1/images/generations")
        self.assertEqual(payload["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(payload["n"], 1)
        self.assertEqual(payload["size"], "1024x1536")
        self.assertEqual(payload["quality"], "high")
        self.assertEqual(result.status, GenerationStatus.SUCCEEDED)
        self.assertEqual(result.images[0].image_bytes, self.image_bytes)
        self.assertEqual(result.images[0].image_mime_type, "image/png")

    def test_models_without_documented_size_or_quality_receive_neither(self):
        def handler(request):
            self.requests.append(request)
            return self.image_response(request)

        provider = self.provider_for(handler)
        result = provider.generate(
            TextToImageRequest(
                model_id="gemini-nano-banana-3",
                prompt="یک منظره",
                output_count=1,
            )
        )

        payload = json.loads(self.requests[0].read())
        self.assertEqual(payload["model"], "gemini-nano-banana-3")
        self.assertNotIn("size", payload)
        self.assertNotIn("quality", payload)
        self.assertEqual(len(result.images), 1)

    def test_image_edit_uses_mock_multipart_endpoint(self):
        def handler(request):
            self.requests.append(request)
            return self.image_response(request)

        provider = self.provider_for(handler)
        result = provider.edit(
            ImageToImageRequest(
                model_id="gpt-image-2.6-flare",
                prompt="ویرایش",
                image_bytes=self.image_bytes,
                image_mime_type="image/png",
                size="1024x1024",
                quality="medium",
            )
        )

        body = self.requests[0].read()
        self.assertEqual(self.requests[0].url.path, "/v1/images/edits")
        self.assertIn(b'name="model"', body)
        self.assertIn(b"gpt-image-2.6-flare", body)
        self.assertIn(b'name="image"; filename="source.png"', body)
        self.assertIn(self.image_bytes, body)
        self.assertIn(b'name="quality"', body)
        self.assertEqual(result.images[0].image_mime_type, "image/png")

    def test_rate_limit_account_and_unavailable_model_errors_are_localized(self):
        cases = (
            (429, "rate_limit_error", ProviderRateLimitError),
            (429, "insufficient_quota", ProviderAccountError),
            (402, "insufficient_quota", ProviderAccountError),
            (404, "model_not_found", ModelUnavailableError),
        )
        for status_code, code, exception_type in cases:
            with self.subTest(status_code=status_code):
                def handler(request):
                    return httpx.Response(
                        status_code,
                        json={
                            "error": {
                                "message": "sensitive provider detail",
                                "type": "api_error",
                                "param": None,
                                "code": code,
                            }
                        },
                        request=request,
                    )

                provider = self.provider_for(handler)
                with self.assertRaises(exception_type) as caught:
                    provider.generate(
                        TextToImageRequest(
                            model_id="gpt-image-2.6-sunburst",
                            prompt="یک تصویر",
                        )
                    )
                self.assertNotIn("sensitive provider detail", str(caught.exception))

    def test_timeout_is_normalized_without_retrying(self):
        def handler(request):
            raise httpx.ReadTimeout(
                "private transport details",
                request=request,
            )

        provider = self.provider_for(handler)

        with self.assertRaises(ProviderTimeoutError) as caught:
            provider.generate(
                TextToImageRequest(
                    model_id="gpt-image-2.6-sunburst",
                    prompt="یک تصویر",
                )
            )

        self.assertNotIn("private transport details", str(caught.exception))

    def test_url_response_is_downloaded_only_through_safe_host_gate(self):
        def handler(request):
            return httpx.Response(
                200,
                json={
                    "created": 1,
                    "data": [{"url": "https://api.avalai.ir/output.png"}],
                },
                request=request,
            )

        provider = self.provider_for(handler)
        with patch.object(
            AvalAIProvider,
            "_download_image",
            return_value=self.image_bytes,
        ) as download:
            result = provider.generate(
                TextToImageRequest(
                    model_id="seedream-5-0-260128",
                    prompt="یک تصویر",
                )
            )

        download.assert_called_once_with("https://api.avalai.ir/output.png")
        self.assertEqual(result.images[0].image_bytes, self.image_bytes)

    def test_rejects_untrusted_image_url_and_invalid_output(self):
        with self.assertRaises(ProviderOutputError):
            AvalAIProvider._download_image("http://127.0.0.1/private")

        with self.assertRaises(ProviderOutputError):
            AvalAIProvider._validate_generated_image(b"not an image")

