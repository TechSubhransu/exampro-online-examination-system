"""
Batches admin configuration.
"""
from django.contrib import admin
from batches.models import Batch, BatchMembership, BatchChangeRequest


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ('name', 'trainer', 'is_active', 'student_count', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'trainer__email')


@admin.register(BatchMembership)
class BatchMembershipAdmin(admin.ModelAdmin):
    list_display = ('student', 'batch', 'is_active', 'joined_at')
    list_filter = ('is_active', 'batch')
    search_fields = ('student__email', 'batch__name')


@admin.register(BatchChangeRequest)
class BatchChangeRequestAdmin(admin.ModelAdmin):
    list_display = ('student', 'from_batch', 'to_batch', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('student__email',)
