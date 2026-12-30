from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils.crypto import get_random_string

from apps.eitaa.authentication import VerifiedEitaaIdentity

from .models import UserProfile


def get_or_create_eitaa_user(identity: VerifiedEitaaIdentity):
    user_model = get_user_model()
    linked_profile = (
        UserProfile.objects.select_related("user")
        .filter(eitaa_user_id=identity.user_id)
        .first()
    )
    if linked_profile:
        return linked_profile.user, False

    base_username = f"eitaa_{identity.user_id}"
    username = base_username
    if user_model.objects.filter(username=username).exists():
        username = f"{base_username}_{get_random_string(8)}"

    try:
        with transaction.atomic():
            user = user_model.objects.create_user(
                username=username,
                password=None,
            )
            UserProfile.objects.create(
                user=user,
                eitaa_user_id=identity.user_id,
                display_name=identity.display_name,
            )
    except IntegrityError:
        linked_profile = (
            UserProfile.objects.select_related("user")
            .filter(eitaa_user_id=identity.user_id)
            .first()
        )
        if linked_profile:
            return linked_profile.user, False
        raise

    return user, True
