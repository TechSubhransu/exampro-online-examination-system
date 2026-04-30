"""
Notifications models — Email Log.
"""
from django.db import models
from django.conf import settings


# Email Log : Logs every email sent by the system for auditing and debugging purposes. Stores recipient, subject, body, status (sent/failed), error message (if failed), timestamp, and sender (admin/trainer).
class EmailLog(models.Model):
    """Logs every email sent by the system for auditing."""
    SENT = 'sent'
    FAILED = 'failed'
    STATUS_CHOICES = [
        (SENT, 'Sent'),
        (FAILED, 'Failed'),
    ]

    recipient = models.EmailField()
    subject = models.CharField(max_length=255)
    body = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=SENT)
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)
    sent_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='sent_emails',
    )

    class Meta:
        db_table = 'email_logs'
        ordering = ['-sent_at']

    def __str__(self):
        return f'Email to {self.recipient}: {self.subject[:50]}'
