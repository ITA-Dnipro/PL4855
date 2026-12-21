from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Message

User = get_user_model()


class MessageModelTests(TestCase):
    fixtures = ["task4_initial_data"]

    def test_message_participants_and_read_state(self):
        sender = User.objects.get(email="investor-demo@example.com")
        recipient = User.objects.get(email="startup-demo@example.com")
        message = Message.objects.create(
            sender=sender, recipient=recipient, body="Interested in your project."
        )
        self.assertEqual(sender.sent_messages.get(), message)
        self.assertEqual(recipient.received_messages.get(), message)
        self.assertFalse(message.is_read)
        message.is_read = True
        message.save(update_fields=["is_read"])
        message.refresh_from_db()
        self.assertTrue(message.is_read)

    def test_self_message_rejected(self):
        user = User.objects.get(email="startup-demo@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Message.objects.create(sender=user, recipient=user, body="Invalid")
