import hashlib
import hmac
import json
import re
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl


MAX_INIT_DATA_BYTES = 8192
MAX_INIT_DATA_FIELDS = 32
MAX_EITAA_USER_ID = (1 << 52) - 1
MAX_FUTURE_AUTH_DATE_SECONDS = 30


class EitaaAuthenticationError(ValueError):
    pass


@dataclass(frozen=True)
class VerifiedEitaaIdentity:
    user_id: int
    display_name: str
    replay_key: str


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EitaaAuthenticationError("Duplicate user data field.")
        result[key] = value
    return result


def verify_init_data(
    init_data,
    *,
    bot_token,
    max_age_seconds=300,
    current_timestamp=None,
):
    if not isinstance(init_data, str) or not init_data:
        raise EitaaAuthenticationError("Missing Eitaa init data.")
    if len(init_data.encode("utf-8")) > MAX_INIT_DATA_BYTES:
        raise EitaaAuthenticationError("Eitaa init data is too large.")
    if not isinstance(bot_token, str) or not bot_token:
        raise EitaaAuthenticationError("Eitaa bot token is not configured.")
    if not isinstance(max_age_seconds, int) or max_age_seconds <= 0:
        raise ValueError("max_age_seconds must be a positive integer.")

    try:
        pairs = parse_qsl(
            init_data,
            keep_blank_values=True,
            strict_parsing=True,
            max_num_fields=MAX_INIT_DATA_FIELDS,
        )
    except (UnicodeDecodeError, ValueError) as exc:
        raise EitaaAuthenticationError("Malformed Eitaa init data.") from exc

    values = dict(pairs)
    if len(values) != len(pairs):
        raise EitaaAuthenticationError("Duplicate Eitaa init data field.")

    received_hash = values.pop("hash", "")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", received_hash):
        raise EitaaAuthenticationError("Invalid Eitaa data hash.")

    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(values.items())
    )
    secret_key = hmac.new(
        b"WebAppData",
        bot_token.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    expected_hash = hmac.new(
        secret_key,
        data_check_string.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected_hash, received_hash.lower()):
        raise EitaaAuthenticationError("Eitaa data signature is invalid.")

    auth_date_value = values.get("auth_date", "")
    if not re.fullmatch(r"[0-9]{1,12}", auth_date_value):
        raise EitaaAuthenticationError("Invalid Eitaa authentication date.")

    auth_date = int(auth_date_value)
    now = int(time.time()) if current_timestamp is None else current_timestamp
    age = now - auth_date
    if age < -MAX_FUTURE_AUTH_DATE_SECONDS or age > max_age_seconds:
        raise EitaaAuthenticationError("Eitaa authentication data has expired.")

    try:
        user = json.loads(
            values.get("user", ""),
            object_pairs_hook=_unique_json_object,
        )
    except (json.JSONDecodeError, EitaaAuthenticationError) as exc:
        raise EitaaAuthenticationError("Invalid Eitaa user data.") from exc

    if not isinstance(user, dict):
        raise EitaaAuthenticationError("Invalid Eitaa user data.")
    user_id = user.get("id")
    if (
        isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or not 1 <= user_id <= MAX_EITAA_USER_ID
    ):
        raise EitaaAuthenticationError("Invalid Eitaa user ID.")

    first_name = user.get("first_name", "")
    last_name = user.get("last_name", "")
    if not isinstance(first_name, str) or not isinstance(last_name, str):
        raise EitaaAuthenticationError("Invalid Eitaa user name.")
    display_name = " ".join((first_name.strip(), last_name.strip())).strip()[:100]

    return VerifiedEitaaIdentity(
        user_id=user_id,
        display_name=display_name,
        replay_key=hashlib.sha256(received_hash.lower().encode("ascii")).hexdigest(),
    )
