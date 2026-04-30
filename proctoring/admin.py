"""
Proctoring admin configuration.
"""
from django.contrib import admin
from proctoring.models import ProctoringWarning, MalpracticeLog


@admin.register(ProctoringWarning)
class ProctoringWarningAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'warning_type', 'timestamp')
    list_filter = ('warning_type',)


@admin.register(MalpracticeLog)
class MalpracticeLogAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'total_warnings', 'auto_submitted', 'timestamp')
    list_filter = ('auto_submitted',)
