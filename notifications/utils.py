"""
Notification utility functions — email sending with logging.
"""
from django.core.mail import send_mail
from django.conf import settings
from notifications.models import EmailLog


def send_notification_email(recipient_email, subject, message, sender_user=None, html_message=None):
    """
    Send an email and log it. Uses Django's send_mail under the hood.
    Falls back to console backend in development.
    """
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        EmailLog.objects.create(
            recipient=recipient_email,
            subject=subject,
            body=message,
            status=EmailLog.SENT,
            sent_by=sender_user,
        )
        return True
    except Exception as e:
        EmailLog.objects.create(
            recipient=recipient_email,
            subject=subject,
            body=message,
            status=EmailLog.FAILED,
            error_message=str(e),
            sent_by=sender_user,
        )
        return False


def send_bulk_result_emails(exam, sender_user=None):
    """
    Send exam results to all students who attempted the exam.
    """
    from exams.models import ExamAttempt, Result
    attempts = ExamAttempt.objects.filter(
        exam=exam
    ).exclude(status=ExamAttempt.IN_PROGRESS).select_related('student', 'result')

    for attempt in attempts:
        try:
            result = attempt.result
            status_text = 'PASS ✓' if result.is_pass else 'FAIL ✗'
            message = (
                f'Dear {attempt.student.full_name},\n\n'
                f'Your results for "{exam.title}" are now available:\n\n'
                f'Marks: {result.obtained_marks}/{result.total_marks}\n'
                f'Percentage: {result.percentage}%\n'
                f'Status: {status_text}\n'
            )
            if result.rank:
                message += f'Rank: {result.rank}\n'
            message += '\nBest regards,\nOnline Examination System'

            send_notification_email(
                recipient_email=attempt.student.email,
                subject=f'Exam Results — {exam.title}',
                message=message,
                sender_user=sender_user,
            )
        except Result.DoesNotExist:
            continue


def send_malpractice_alert(attempt, warning_type):
    """
    Notify trainer and student about malpractice / auto-submit.
    """
    student = attempt.student
    exam = attempt.exam
    trainer = exam.created_by

    # Notify student
    send_notification_email(
        recipient_email=student.email,
        subject=f'Exam Auto-Submitted — {exam.title}',
        message=(
            f'Dear {student.full_name},\n\n'
            f'Your exam "{exam.title}" has been auto-submitted due to '
            f'repeated malpractice violations ({warning_type}).\n\n'
            f'Total warnings: {attempt.warning_count}\n\n'
            f'If you believe this was an error, please contact your trainer.'
        ),
    )

    # Notify trainer
    if trainer:
        send_notification_email(
            recipient_email=trainer.email,
            subject=f'Malpractice Alert — {student.full_name} — {exam.title}',
            message=(
                f'Student {student.full_name} ({student.email}) has been '
                f'auto-submitted from exam "{exam.title}" due to malpractice.\n\n'
                f'Violation type: {warning_type}\n'
                f'Total warnings: {attempt.warning_count}\n'
            ),
        )
