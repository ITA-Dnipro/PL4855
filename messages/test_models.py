from django.test import SimpleTestCase

from .models import Message


class MessageStringTests(SimpleTestCase):
    def test_message_string_representation(self):
        message = Message(pk=1)
        self.assertEqual(str(message), "Message 1")
