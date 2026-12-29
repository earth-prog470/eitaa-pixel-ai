from unittest.mock import patch

from django.test import SimpleTestCase

from apps.ai_engine.credentials import get_required_api_key
from apps.ai_engine.exceptions import MissingProviderAPIKey


class ProviderCredentialTests(SimpleTestCase):
    def test_reads_api_key_from_environment(self):
        with patch.dict("os.environ", {"TEST_IMAGE_API_KEY": "test-key"}):
            self.assertEqual(get_required_api_key("TEST_IMAGE_API_KEY"), "test-key")

    def test_missing_api_key_fails_without_disclosing_a_value(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(MissingProviderAPIKey) as caught:
                get_required_api_key("TEST_IMAGE_API_KEY")

        self.assertIn("TEST_IMAGE_API_KEY", str(caught.exception))
        self.assertNotIn("test-key", str(caught.exception))

    def test_rejects_invalid_environment_variable_names(self):
        with self.assertRaises(ValueError):
            get_required_api_key("image-api-key")
