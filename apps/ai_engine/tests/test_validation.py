from io import BytesIO

from PIL import Image
from django.test import SimpleTestCase

from apps.ai_engine.exceptions import InvalidGenerationInput
from apps.ai_engine.validation import (
    MAX_UPLOAD_BYTES,
    validate_image_to_image_request,
    validate_text_to_image_request,
)


def make_png(width=64, height=64):
    stream = BytesIO()
    Image.new("RGB", (width, height), color="purple").save(stream, format="PNG")
    stream.seek(0)
    return stream


class GenerationInputValidationTests(SimpleTestCase):
    def test_normalizes_prompt_and_accepts_supported_dimensions(self):
        request = validate_text_to_image_request("  یک منظره  ", width=512, height=768)

        self.assertEqual(request.prompt, "یک منظره")
        self.assertEqual((request.width, request.height), (512, 768))

    def test_rejects_blank_prompt_and_invalid_dimensions(self):
        for prompt, dimensions in (
            ("  ", {"width": 512, "height": 512}),
            ("یک تصویر", {"width": 63, "height": 512}),
            ("یک تصویر", {"width": 513, "height": 512}),
            ("یک تصویر", {"width": True, "height": 512}),
        ):
            with self.subTest(prompt=prompt, dimensions=dimensions):
                with self.assertRaises(InvalidGenerationInput):
                    validate_text_to_image_request(prompt, **dimensions)

    def test_accepts_real_png_and_preserves_upload_position(self):
        upload = make_png()

        request = validate_image_to_image_request("ویرایش تصویر", upload)

        self.assertEqual(request.image_mime_type, "image/png")
        self.assertTrue(request.image_bytes.startswith(b"\x89PNG"))
        self.assertEqual(upload.tell(), 0)

    def test_rejects_non_image_and_over_limit_uploads(self):
        for upload in (b"not an image", b"x" * (MAX_UPLOAD_BYTES + 1)):
            with self.subTest(size=len(upload)):
                with self.assertRaises(InvalidGenerationInput):
                    validate_image_to_image_request("ویرایش", upload)

    def test_rejects_unsupported_dimensions_and_strength(self):
        with self.assertRaises(InvalidGenerationInput):
            validate_image_to_image_request(
                "ویرایش",
                make_png(width=2_056, height=64),
            )

        with self.assertRaises(InvalidGenerationInput):
            validate_image_to_image_request(
                "ویرایش",
                make_png(),
                strength=float("nan"),
            )
