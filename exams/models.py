"""
Exams models — Exam, Question, Option, ExamAttempt, StudentAnswer, Result.
"""
from django.db import models
from django.conf import settings


# Exam ←→ Batch : One exam is assigned to one batch, but a batch can have multiple exams. Trainer creates exams for their batch.
class Exam(models.Model):
    """An examination assigned to a batch."""
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    batch = models.ForeignKey('batches.Batch', on_delete=models.CASCADE, related_name='exams')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_exams',
        limit_choices_to={'role': 'trainer'},
    )
    start_time = models.DateTimeField(help_text='Exam start time (timezone-aware)')
    end_time = models.DateTimeField(help_text='Exam end time (timezone-aware)')
    duration_minutes = models.PositiveIntegerField(help_text='Duration in minutes')
    total_marks = models.PositiveIntegerField(default=0)
    passing_marks = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False, help_text='Results published?')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'exams'
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['batch', 'start_time']),
        ]

    def __str__(self):
        return f'{self.title} — {self.batch.name}'

    @property
    def question_count(self):
        return self.questions.count()


# Exam ←→ Question : One exam has multiple questions, but each question belongs to one exam.
class Question(models.Model):
    """A question within an exam."""
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    marks = models.PositiveIntegerField(default=1)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'questions'
        ordering = ['order']

    def __str__(self):
        return f'Q{self.order}: {self.text[:50]}'

#  Question ←→ Option : One question has multiple options, but each option belongs to one question. (MCQ format)
class Option(models.Model):
    """An answer option for a question (MCQ format)."""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)

    class Meta:
        db_table = 'options'

    def __str__(self):
        return f'{self.text[:50]} ({"✓" if self.is_correct else "✗"})'


# Student  ←→ Exam : Many students can attempt one exam, and a student can attempt multiple exams. Student attempts are tracked in ExamAttempt.
class ExamAttempt(models.Model):
    """Tracks a student's attempt at an exam."""
    IN_PROGRESS = 'in_progress'
    SUBMITTED = 'submitted'
    AUTO_SUBMITTED_TIMEOUT = 'auto_submitted_timeout'
    AUTO_SUBMITTED_MALPRACTICE = 'auto_submitted_malpractice'
    STATUS_CHOICES = [
        (IN_PROGRESS, 'In Progress'),
        (SUBMITTED, 'Submitted'),
        (AUTO_SUBMITTED_TIMEOUT, 'Auto-Submitted (Timeout)'),
        (AUTO_SUBMITTED_MALPRACTICE, 'Auto-Submitted (Malpractice)'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exam_attempts',
    )
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='attempts')
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=IN_PROGRESS)
    terms_accepted = models.BooleanField(default=False)
    warning_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'exam_attempts'
        unique_together = ['student', 'exam']
        indexes = [
            models.Index(fields=['student', 'exam']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'{self.student.full_name} — {self.exam.title} ({self.status})'


# ExamAttempt ←→ StudentAnswer : One exam attempt has multiple student answers (one per question), but each student answer belongs to one exam attempt.
class StudentAnswer(models.Model):
    """A student's answer to a specific question."""
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='student_answers')
    selected_option = models.ForeignKey(
        Option, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='selections',
    )
    answered_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'student_answers'
        unique_together = ['attempt', 'question']

    def __str__(self):
        return f'Answer for Q{self.question.order}'

    @property
    def is_correct(self):
        if self.selected_option:
            return self.selected_option.is_correct
        return False


# ExamAttempt ←→ Result : One exam attempt has one result, but a result belongs to one exam attempt. Result is computed after submission and contains total marks, obtained marks, percentage, rank, and pass/fail status.
class Result(models.Model):
    """Computed result for a student's exam attempt."""
    attempt = models.OneToOneField(ExamAttempt, on_delete=models.CASCADE, related_name='result')
    total_marks = models.PositiveIntegerField(default=0)
    obtained_marks = models.PositiveIntegerField(default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    rank = models.PositiveIntegerField(null=True, blank=True)
    is_pass = models.BooleanField(default=False)
    calculated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'results'

    def __str__(self):
        return f'{self.attempt.student.full_name}: {self.obtained_marks}/{self.total_marks}'
