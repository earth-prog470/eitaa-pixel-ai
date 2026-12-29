from django.test import TestCase
from django.urls import reverse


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
