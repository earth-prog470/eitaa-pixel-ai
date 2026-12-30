import hashlib
import hmac
import json
from urllib.parse import urlencode

from django.test import SimpleTestCase

from apps.eitaa.authentication import (
    EitaaAuthenticationError,
    MAX_EITAA_USER_ID,
    verify_init_data,
)


BOT_TOKEN = "test-token-not-a-real-credential"
CURRENT_TIMESTAMP = 1_700_000_000


def signed_init_data(*, user=None, auth_date=CURRENT_TIMESTAMP, extra=()):
    values = {
        "auth_date": str(auth_date),
        "user": json.dumps(
            user
            if user is not None
            else {"id": 1234567890123, "first_name": "Pixel", "last_name": "User"},
            separators=(",", ":"),
        ),
        **dict(extra),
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


class VerifyInitDataTests(SimpleTestCase):
    def test_accepts_signed_identity_and_52_bit_user_id(self):
        identity = verify_init_data(
            signed_init_data(),
            bot_token=BOT_TOKEN,
            current_timestamp=CURRENT_TIMESTAMP,
        )

        self.assertEqual(identity.user_id, 1234567890123)
        self.assertEqual(identity.display_name, "Pixel User")
        self.assertEqual(len(identity.replay_key), 64)

    def test_rejects_tampered_payload_and_duplicate_fields(self):
        signed = signed_init_data().replace("Pixel", "Other")
        duplicate = signed_init_data() + "&auth_date=1700000000"

        for init_data in (signed, duplicate):
            with self.subTest(init_data=init_data):
                with self.assertRaises(EitaaAuthenticationError):
                    verify_init_data(
                        init_data,
                        bot_token=BOT_TOKEN,
                        current_timestamp=CURRENT_TIMESTAMP,
                    )

    def test_rejects_expired_or_future_authentication_data(self):
        for auth_date in (CURRENT_TIMESTAMP - 301, CURRENT_TIMESTAMP + 31):
            with self.subTest(auth_date=auth_date):
                with self.assertRaises(EitaaAuthenticationError):
                    verify_init_data(
                        signed_init_data(auth_date=auth_date),
                        bot_token=BOT_TOKEN,
                        current_timestamp=CURRENT_TIMESTAMP,
                    )

    def test_rejects_missing_user_and_unsupported_user_ids(self):
        invalid_users = (
            {},
            {"id": True},
            {"id": MAX_EITAA_USER_ID + 1},
            {"id": 1, "first_name": 4},
        )
        for user in invalid_users:
            with self.subTest(user=user):
                with self.assertRaises(EitaaAuthenticationError):
                    verify_init_data(
                        signed_init_data(user=user),
                        bot_token=BOT_TOKEN,
                        current_timestamp=CURRENT_TIMESTAMP,
                    )

    def test_rejects_invalid_input_and_oversized_payload(self):
        for init_data in ("", "hash=invalid", "auth_date=1&user=x&" + "x" * 8192):
            with self.subTest(init_data=init_data[:40]):
                with self.assertRaises(EitaaAuthenticationError):
                    verify_init_data(init_data, bot_token=BOT_TOKEN)
