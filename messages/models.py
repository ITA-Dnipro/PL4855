from django.conf import settings
from django.db import models


class Message(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_messages",
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_messages",
    )
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "messages"
        ordering = ("-created_at", "-pk")
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(sender=models.F("recipient")),
                name="message_distinct_participants",
            ),
        ]
        indexes = [
            models.Index(
                fields=("recipient", "is_read", "-created_at"), name="message_inbox_idx"
            ),
            models.Index(fields=("sender", "-created_at"), name="message_sender_date"),
        ]

    def __str__(self):
        return f"Message {self.pk}"
