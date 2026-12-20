from django.test import SimpleTestCase

from .models import Notification


class NotificationStringTests(SimpleTestCase):
    def test_notification_string_representation(self):
        notification = Notification(title="New message")
        self.assertEqual(str(notification), "New message")
