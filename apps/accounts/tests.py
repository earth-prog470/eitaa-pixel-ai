from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.eitaa.authentication import VerifiedEitaaIdentity
from apps.accounts.models import UserProfile
from apps.accounts.services import get_or_create_eitaa_user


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
