import hashlib
import hmac
import json
from unittest.mock import patch
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.accounts.services import get_or_create_eitaa_user
from apps.eitaa.authentication import VerifiedEitaaIdentity


BOT_TOKEN = "test-token-not-a-real-credential"
AUTH_TIMESTAMP = 1_700_000_000


def signed_eitaa_init_data(user_id=70001):
    values = {
        "auth_date": str(AUTH_TIMESTAMP),
        "user": json.dumps(
            {"id": user_id, "first_name": "Verified", "last_name": "Eitaa"},
            separators=(",", ":"),
        ),
    }
    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(values.items())
    )
    secret_key = hmac.new(
        b"WebAppData",
        BOT_TOKEN.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    values["hash"] = hmac.new(
        secret_key,
        data_check_string.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return urlencode(values)


class EitaaAccountProvisioningTests(TestCase):
    def test_creates_account_once_for_verified_eitaa_identity(self):
        identity = VerifiedEitaaIdentity(12345, "Verified Name", "replay-key")

        user, created = get_or_create_eitaa_user(identity)
        same_user, created_again = get_or_create_eitaa_user(identity)

        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(same_user.pk, user.pk)
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.profile.eitaa_user_id, identity.user_id)
        self.assertEqual(user.profile.display_name, identity.display_name)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_username_collision_does_not_link_an_unrelated_local_user(self):
        local_user = get_user_model().objects.create_user(
            username="eitaa_98765",
            password="local-password",
        )
        identity = VerifiedEitaaIdentity(98765, "Verified Name", "other-key")

        eitaa_user, created = get_or_create_eitaa_user(identity)

        self.assertTrue(created)
        self.assertNotEqual(eitaa_user.pk, local_user.pk)
        self.assertFalse(UserProfile.objects.filter(user=local_user).exists())
        self.assertEqual(eitaa_user.profile.eitaa_user_id, identity.user_id)

    def test_eitaa_user_id_is_unique_but_unlinked_profiles_are_allowed(self):
        first_user = get_user_model().objects.create_user(
            username="first",
            password="password",
        )
        second_user = get_user_model().objects.create_user(
            username="second",
            password="password",
        )
        UserProfile.objects.create(user=first_user, eitaa_user_id=34567)
        UserProfile.objects.create(user=second_user)

        with self.assertRaises(IntegrityError), transaction.atomic():
            UserProfile.objects.create(user_id=second_user.pk, eitaa_user_id=34567)


@override_settings(
    EITAA_BOT_TOKEN=BOT_TOKEN,
    EITAA_AUTH_MAX_AGE_SECONDS=300,
)
class EitaaLoginViewTests(TestCase):
    @patch("apps.eitaa.authentication.time.time", return_value=AUTH_TIMESTAMP)
    def test_signed_login_creates_session_and_replay_is_rejected(self, _):
        session = self.client.session
        session["before_login"] = "preserved"
        session.save()
        previous_session_key = session.session_key
        init_data = signed_eitaa_init_data()

        response = self.client.post(
            reverse("accounts:eitaa_login"),
            {"init_data": init_data},
        )

        self.assertRedirects(response, "/studio/", fetch_redirect_response=False)
        self.assertNotEqual(self.client.session.session_key, previous_session_key)
        self.assertEqual(get_user_model().objects.count(), 1)
        user = get_user_model().objects.get()
        self.assertEqual(user.profile.eitaa_user_id, 70001)
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

        replay_response = self.client.post(
            reverse("accounts:eitaa_login"),
            {"init_data": init_data},
        )
        self.assertEqual(replay_response.status_code, 409)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_browser_identity_fields_are_not_accepted(self):
        response = self.client.post(
            reverse("accounts:eitaa_login"),
            {"user_id": "70002", "username": "attacker"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 0)
        self.assertNotIn("_auth_user_id", self.client.session)

    @override_settings(EITAA_BOT_TOKEN="")
    def test_missing_server_token_disables_eitaa_login(self):
        response = self.client.post(
            reverse("accounts:eitaa_login"),
            {"init_data": signed_eitaa_init_data()},
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_eitaa_login_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)

        response = client.post(
            reverse("accounts:eitaa_login"),
            {"init_data": signed_eitaa_init_data()},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_eitaa_login_requires_post(self):
        response = self.client.get(reverse("accounts:eitaa_login"))

        self.assertEqual(response.status_code, 405)

    def test_login_page_uses_official_sdk_but_posts_only_raw_init_data(self):
        response = self.client.get(reverse("login"))

        self.assertContains(
            response,
            "https://developer.eitaa.com/eitaa-web-app.js",
        )
        self.assertContains(response, 'name="init_data"')
        self.assertContains(response, "window.Eitaa.WebApp")

    def test_django_password_login_and_admin_remain_available(self):
        user = get_user_model().objects.create_user(
            username="local-admin",
            password="local-password",
            is_staff=True,
            is_superuser=True,
        )

        admin_response = self.client.get("/admin/")
        self.assertEqual(admin_response.status_code, 302)
        self.assertIn("/admin/login/", admin_response["Location"])

        response = self.client.post(
            reverse("login"),
            {"username": user.username, "password": "local-password"},
        )

        self.assertRedirects(response, "/studio/", fetch_redirect_response=False)
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

    def test_profile_is_private_and_logout_is_post_only(self):
        profile_url = reverse("accounts:profile")
        response = self.client.get(profile_url)
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={profile_url}",
            fetch_redirect_response=False,
        )

        user = get_user_model().objects.create_user(
            username="profile-user",
            password="local-password",
        )
        self.client.force_login(user)
        self.assertContains(self.client.get(profile_url), user.username)

        logout_url = reverse("accounts:logout")
        self.assertEqual(self.client.get(logout_url).status_code, 405)
        logout_response = self.client.post(logout_url)
        self.assertRedirects(logout_response, "/", fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)

    @override_settings(SESSION_COOKIE_SECURE=True)
    @patch("apps.eitaa.authentication.time.time", return_value=AUTH_TIMESTAMP)
    def test_authenticated_session_cookie_is_restricted(self, _):
        response = self.client.post(
            reverse("accounts:eitaa_login"),
            {"init_data": signed_eitaa_init_data(70003)},
        )

        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(cookie["max-age"], 60 * 60 * 24 * 7)
        self.assertTrue(bool(cookie["secure"]))
