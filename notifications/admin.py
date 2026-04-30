"""
Notifications admin configuration.
"""
from django.contrib import admin
from notifications.models import EmailLog


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'subject', 'status', 'sent_at', 'sent_by')
    list_filter = ('status',)
    search_fields = ('recipient', 'subject')
    readonly_fields = ('recipient', 'subject', 'body', 'status', 'error_message', 'sent_at', 'sent_by')
