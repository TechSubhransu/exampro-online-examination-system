# """
# Proctoring views — API endpoints for reporting violations and auto-submit.
# """
# import json
# from django.http import JsonResponse
# from django.views.decorators.http import require_POST
# from django.views.decorators.csrf import csrf_exempt
# from django.shortcuts import get_object_or_404
# from django.utils import timezone
# from django.conf import settings
# from django.contrib.auth.decorators import login_required

# from proctoring.models import ProctoringWarning, MalpracticeLog
# from exams.models import ExamAttempt
# from exams.services import calculate_results
# from notifications.utils import send_malpractice_alert


# @login_required
# @require_POST
# def report_warning(request):
#     """
#     API endpoint: Frontend JS reports a proctoring violation.
#     If warnings >= threshold, auto-submit the exam.

#     Expected POST body (JSON):
#     {
#         "attempt_id": <int>,
#         "warning_type": "tab_switch" | "window_blur" | "camera_off" | "face_not_detected",
#         "details": "<optional details>"
#     }
#     """
#     try:
#         data = json.loads(request.body)
#         attempt_id = data.get('attempt_id')
#         warning_type = data.get('warning_type')
#         details = data.get('details', '')

#         attempt = get_object_or_404(
#             ExamAttempt, id=attempt_id, student=request.user, status=ExamAttempt.IN_PROGRESS
#         )

#         # Log the warning
#         ProctoringWarning.objects.create(
#             attempt=attempt,
#             warning_type=warning_type,
#             details=details,
#         )

#         # Increment warning count
#         attempt.warning_count += 1
#         attempt.save(update_fields=['warning_count'])

#         max_warnings = settings.PROCTORING_MAX_WARNINGS

#         if attempt.warning_count >= max_warnings:
#             # Auto-submit due to malpractice
#             attempt.status = ExamAttempt.AUTO_SUBMITTED_MALPRACTICE
#             attempt.submitted_at = timezone.now()
#             attempt.save()

#             # Log malpractice
#             MalpracticeLog.objects.create(
#                 attempt=attempt,
#                 total_warnings=attempt.warning_count,
#                 auto_submitted=True,
#             )

#             # Calculate results
#             calculate_results(attempt)

#             # Send email notifications
#             send_malpractice_alert(attempt, warning_type)

#             return JsonResponse({
#                 'status': 'auto_submitted',
#                 'message': 'Exam auto-submitted due to malpractice.',
#                 'warning_count': attempt.warning_count,
#             })

#         remaining = max_warnings - attempt.warning_count
#         return JsonResponse({
#             'status': 'warning_recorded',
#             'warning_count': attempt.warning_count,
#             'remaining_warnings': remaining,
#             'message': f'Warning! {remaining} warning(s) remaining before auto-submit.',
#         })

#     except json.JSONDecodeError:
#         return JsonResponse({'status': 'error', 'message': 'Invalid JSON.'}, status=400)
#     except Exception as e:
#         return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from exams.models import ExamAttempt
from proctoring.models import ProctoringWarning
from exams.service import calculate_result, calculate_ranking


WARNING_LIMIT = 3


def report_warning(request):
    attempt_id = request.POST.get("attempt_id")
    warning_type = request.POST.get("warning_type")

    attempt = get_object_or_404(ExamAttempt, id=attempt_id)

    # Create warning
    ProctoringWarning.objects.create(
        attempt=attempt,
        warning_type=warning_type
    )

    attempt.warning_count += 1
    attempt.save()

    # 🔥 ESCALATION LOGIC
    if attempt.warning_count >= WARNING_LIMIT:
        attempt.status = ExamAttempt.AUTO_SUBMITTED_MALPRACTICE
        attempt.submitted_at = timezone.now()
        attempt.save()

        # Calculate result automatically
        calculate_result(attempt)
        calculate_ranking(attempt.exam)

        return JsonResponse({
            "status": "auto_submitted_malpractice"
        })

    return JsonResponse({
        "status": "warning_recorded",
        "warning_count": attempt.warning_count
    })