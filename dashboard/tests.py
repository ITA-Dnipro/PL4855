from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Notification

User = get_user_model()


class NotificationModelTests(TestCase):
    fixtures = ["task4_initial_data"]

    def test_notification_belongs_to_recipient_and_actor_can_be_removed(self):
        recipient = User.objects.get(email="investor-demo@example.com")
        actor = User.objects.get(email="startup-demo@example.com")
        notice = Notification.objects.create(
            recipient=recipient,
            actor=actor,
            kind=Notification.Kind.PROJECT_UPDATE,
            title="Project updated",
        )
        self.assertEqual(recipient.notifications.get(), notice)
        self.assertFalse(notice.is_read)
        actor.delete()
        notice.refresh_from_db()
        self.assertIsNone(notice.actor)
        self.assertEqual(notice.recipient, recipient)

    def test_invalid_notification_kind_rejected(self):
        user = User.objects.get(email="startup-demo@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Notification.objects.create(recipient=user, title="Invalid", kind="unknown")
