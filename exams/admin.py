"""
Exams admin configuration.
"""
from django.contrib import admin
from exams.models import Exam, Question, Option, ExamAttempt, StudentAnswer, Result


class OptionInline(admin.TabularInline):
    model = Option
    extra = 4


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'batch', 'created_by', 'start_time', 'end_time', 'duration_minutes', 'is_published')
    list_filter = ('is_published', 'batch')
    search_fields = ('title', 'batch__name')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('exam', 'text_preview', 'marks', 'order')
    list_filter = ('exam',)
    inlines = [OptionInline]

    def text_preview(self, obj):
        return obj.text[:60]
    text_preview.short_description = 'Question'


@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ('student', 'exam', 'status', 'warning_count', 'started_at', 'submitted_at')
    list_filter = ('status', 'exam')
    search_fields = ('student__email',)


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'total_marks', 'obtained_marks', 'percentage', 'rank', 'is_pass')
    list_filter = ('is_pass',)
