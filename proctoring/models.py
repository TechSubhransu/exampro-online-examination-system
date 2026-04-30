"""
Proctoring models — Warnings and Malpractice Logs.
"""
from django.db import models


# ProctoringWarning : Individual proctoring violation event. Stores attempt reference, warning type (tab switch, window blur, camera off, face not detected), details (optional), and timestamp.
class ProctoringWarning(models.Model):
    """Individual proctoring violation event."""
    TAB_SWITCH = 'tab_switch'
    WINDOW_BLUR = 'window_blur'
    CAMERA_OFF = 'camera_off'
    FACE_NOT_DETECTED = 'face_not_detected'
    WARNING_TYPES = [
        (TAB_SWITCH, 'Tab Switch'),
        (WINDOW_BLUR, 'Window Blur'),
        (CAMERA_OFF, 'Camera Disabled'),
        (FACE_NOT_DETECTED, 'Face Not Detected'),
    ]

    attempt = models.ForeignKey(
        'exams.ExamAttempt', on_delete=models.CASCADE, related_name='proctoring_warnings'
    )
    warning_type = models.CharField(max_length=20, choices=WARNING_TYPES)
    details = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'proctoring_warnings'
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.get_warning_type_display()} — {self.attempt}'


# MalpracticeLog : Summary log when malpractice threshold is reached. Stores attempt reference, total warnings, auto-submission status, and timestamp.
class MalpracticeLog(models.Model):
    """Summary log when malpractice threshold is reached."""
    attempt = models.OneToOneField(
        'exams.ExamAttempt', on_delete=models.CASCADE, related_name='malpractice_log'
    )
    total_warnings = models.PositiveIntegerField(default=0)
    auto_submitted = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'malpractice_logs'

    def __str__(self):
        return f'Malpractice: {self.attempt} — {self.total_warnings} warnings'
