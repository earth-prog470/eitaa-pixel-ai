from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.ai_engine.domain import (
    GeneratedImage as GeneratedImageData,
    GenerationResult,
    GenerationStatus,
)
from apps.ai_engine.exceptions import ProviderAccountError, ProviderRateLimitError
from apps.ai_engine.models import GeneratedImage, GenerationJob


def png_bytes():
    stream = BytesIO()
    Image.new("RGB", (64, 64), color="blue").save(stream, format="PNG")
    return stream.getvalue()


class StudioPageTests(TestCase):
    def test_homepage_renders_persian_dashboard(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "به پیکسل‌ای‌آی خوش آمدید")
        self.assertContains(response, 'href="/studio/"')

    def test_health_endpoint_returns_json_status(self):
        response = self.client.get(reverse("health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertEqual(response["Content-Type"], "application/json")


class ImageGenerationViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="pixel-user",
            password="strong-test-password",
        )
        self.client.force_login(self.user)
        cache.clear()
        self.media_directory = TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        self.media_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.image_data = png_bytes()
        self.success = GenerationResult(
            provider="avalai",
            status=GenerationStatus.SUCCEEDED,
            demo=False,
            message="تولید شد",
            images=(
                GeneratedImageData(
                    image_bytes=self.image_data,
                    image_mime_type="image/png",
                ),
            ),
        )

    def test_studio_shows_persian_catalog_and_default_model(self):
        response = self.client.get(reverse("studio"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "مدل‌های تصویر")
        self.assertContains(response, "GPT Image 2.6 Sunburst")
        self.assertContains(response, "پیش‌فرض")
        self.client.logout()
        response = self.client.get(reverse("studio"))
        self.assertContains(response, reverse("login"))

    def mock_successful_service(self):
        service_patch = patch("apps.studio.views.GenerationService")
        service = service_patch.start()
        self.addCleanup(service_patch.stop)

        def generate(*_args, on_status_change=None, **_kwargs):
            self.assertTrue(_args)
            self.assertIn("model_id", _kwargs)
            if on_status_change:
                on_status_change(GenerationStatus.PROCESSING)
                on_status_change(GenerationStatus.SUCCEEDED)
            return self.success

        service.return_value.text_to_image.side_effect = generate
        service.return_value.image_to_image.side_effect = generate
        return service

    def post_data(self, **overrides):
        data = {
            "model_id": "gpt-image-2.6-sunburst",
            "prompt": "یک منظرهٔ آبی",
            "size": "",
            "quality": "",
            "output_count": "1",
            "confirm_cost": "on",
        }
        data.update(overrides)
        return data

    def test_generation_persists_outputs_and_serves_them_only_to_owner(self):
        service = self.mock_successful_service()
        response = self.client.post(
            reverse("image-generation"),
            self.post_data(),
        )

        self.assertRedirects(response, reverse("studio"))
        job = GenerationJob.objects.get(owner=self.user)
        output = GeneratedImage.objects.get(job=job)
        self.assertEqual(job.status, GenerationJob.Status.SUCCEEDED)
        self.assertTrue(output.image.name.startswith(f"generated/{self.user.pk}/"))
        service.return_value.text_to_image.assert_called_once()

        image_response = self.client.get(
            reverse("generated-image", args=(output.pk,))
        )
        self.assertEqual(image_response.status_code, 200)
        self.assertEqual(b"".join(image_response.streaming_content), self.image_data)
        self.assertEqual(image_response["Cache-Control"], "private, no-store")

        other_user = get_user_model().objects.create_user(username="other-user")
        self.client.force_login(other_user)
        unauthorized_response = self.client.get(
            reverse("generated-image", args=(output.pk,))
        )
        self.assertEqual(unauthorized_response.status_code, 404)
        history_response = self.client.get(reverse("studio"))
        self.assertNotContains(history_response, "یک منظرهٔ آبی")

    def test_untrusted_model_is_rejected_before_provider_invocation(self):
        service = self.mock_successful_service()
        response = self.client.post(
            reverse("image-generation"),
            self.post_data(model_id="not-in-catalog"),
        )

        self.assertEqual(response.status_code, 400)
        service.return_value.text_to_image.assert_not_called()
        self.assertFalse(GenerationJob.objects.exists())

    def test_cost_confirmation_is_required_and_csrf_is_enforced(self):
        service = self.mock_successful_service()
        response = self.client.post(
            reverse("image-generation"),
            self.post_data(confirm_cost=""),
        )
        self.assertEqual(response.status_code, 400)
        service.return_value.text_to_image.assert_not_called()

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)
        response = csrf_client.post(
            reverse("image-generation"),
            self.post_data(),
        )
        self.assertEqual(response.status_code, 403)

    def test_edit_endpoint_requires_and_validates_uploaded_image(self):
        service = self.mock_successful_service()
        response = self.client.post(
            reverse("image-edit"),
            self.post_data(operation="text-to-image"),
        )
        self.assertEqual(response.status_code, 400)
        service.return_value.image_to_image.assert_not_called()

        response = self.client.post(
            reverse("image-edit"),
            {
                **self.post_data(),
                "source_image": SimpleUploadedFile(
                    "source.png",
                    self.image_data,
                    content_type="image/png",
                ),
            },
        )
        self.assertRedirects(response, reverse("studio"))
        service.return_value.image_to_image.assert_called_once()

    def test_generation_is_rate_limited_and_requires_login(self):
        self.mock_successful_service()
        response = self.client.post(
            reverse("image-generation"),
            self.post_data(),
        )
        self.assertEqual(response.status_code, 302)
        response = self.client.post(
            reverse("image-generation"),
            self.post_data(),
        )
        self.assertEqual(response.status_code, 429)

        self.client.logout()
        response = self.client.post(
            reverse("image-generation"),
            self.post_data(),
        )
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('image-generation')}",
        )

    def test_provider_rate_and_account_errors_have_safe_status_and_message(self):
        cases = (
            (ProviderRateLimitError("raw provider detail"), 429),
            (ProviderAccountError("raw provider detail"), 402),
        )
        for error, expected_status in cases:
            with self.subTest(error=type(error).__name__):
                cache.clear()
                service_patch = patch("apps.studio.views.GenerationService")
                service = service_patch.start()
                self.addCleanup(service_patch.stop)
                service.return_value.text_to_image.side_effect = error

                response = self.client.post(
                    reverse("image-generation"),
                    self.post_data(),
                )

                self.assertEqual(response.status_code, expected_status)
                self.assertNotContains(
                    response,
                    "raw provider detail",
                    status_code=expected_status,
                )
                job = GenerationJob.objects.latest("created_at")
                self.assertEqual(job.status, GenerationJob.Status.FAILED)
                self.assertTrue(job.error_message)

    def test_media_files_are_not_publicly_served(self):
        response = self.client.get("/media/generated/private.png")
        self.assertEqual(response.status_code, 404)
