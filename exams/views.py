"""
Exams views — exam creation, question management, exam taking, results.
"""
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.db.models import Count, Sum

from accounts.decorators import student_required, trainer_required
from exams.models import Exam, Question, Option, ExamAttempt, StudentAnswer, Result
from batches.models import BatchMembership
from exams.services import calculate_results, compute_rankings
from exams.service import calculate_result, calculate_ranking


# ── Trainer Views ──────────────────────────────────────────────────────────


@trainer_required
def create_exam(request):
    """Trainer creates a new exam."""
    from batches.models import Batch
    trainer_batches = Batch.objects.filter(trainer=request.user, is_active=True)

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        batch_id = request.POST.get('batch')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        duration = request.POST.get('duration_minutes')
        total_marks = request.POST.get('total_marks', 0)
        passing_marks = request.POST.get('passing_marks', 0)

        try:
            batch = Batch.objects.get(id=batch_id, trainer=request.user)
            exam = Exam.objects.create(
                title=title,
                description=description,
                batch=batch,
                created_by=request.user,
                start_time=start_time,
                end_time=end_time,
                duration_minutes=int(duration),
                total_marks=int(total_marks),
                passing_marks=int(passing_marks),
            )
            messages.success(request, f'Exam "{title}" created successfully!')
            return redirect('exams:add_questions', exam_id=exam.id)
        except Exception as e:
            messages.error(request, f'Error creating exam: {str(e)}')

    return render(request, 'exams/create_exam.html', {'batches': trainer_batches})


@trainer_required
def add_questions(request, exam_id):
    """Trainer adds questions to an exam."""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)

    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        marks = int(request.POST.get('marks', 1))
        options = request.POST.getlist('options')
        correct_option = int(request.POST.get('correct_option', 0))

        # Get next order number
        last_order = exam.questions.count()

        question = Question.objects.create(
            exam=exam,
            text=question_text,
            marks=marks,
            order=last_order + 1,
        )

        for i, option_text in enumerate(options):
            if option_text.strip():
                Option.objects.create(
                    question=question,
                    text=option_text.strip(),
                    is_correct=(i == correct_option),
                )

        # Update exam total marks
        exam.total_marks = exam.questions.aggregate(total=Sum('marks'))['total'] or 0
        exam.save()

        messages.success(request, 'Question added successfully!')
        return redirect('exams:add_questions', exam_id=exam.id)

    questions = exam.questions.prefetch_related('options')
    return render(request, 'exams/add_questions.html', {'exam': exam, 'questions': questions})


@trainer_required
def exam_results_trainer(request, exam_id):
    """Trainer views exam results and rankings."""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    attempts = ExamAttempt.objects.filter(
        exam=exam
    ).exclude(
        status=ExamAttempt.IN_PROGRESS
    ).select_related('student', 'result').order_by('result__rank')

    return render(request, 'exams/exam_results_trainer.html', {
        'exam': exam,
        'attempts': attempts,
    })


@trainer_required
def publish_results(request, exam_id):
    """Trainer publishes results and computes rankings."""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)

    # Calculate results for all completed attempts
    attempts = ExamAttempt.objects.filter(
        exam=exam
    ).exclude(status=ExamAttempt.IN_PROGRESS)

    for attempt in attempts:
        calculate_results(attempt)

    # Compute rankings
    compute_rankings(exam)

    exam.is_published = True
    exam.save()

    messages.success(request, f'Results published for "{exam.title}"!')
    return redirect('exams:exam_results_trainer', exam_id=exam.id)


@trainer_required
def send_results_email(request, exam_id):
    """Trainer emails results to all students."""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    from notifications.utils import send_bulk_result_emails
    send_bulk_result_emails(exam, sender_user=request.user)
    messages.success(request, f'Results emailed to all students of "{exam.title}"!')
    return redirect('exams:exam_results_trainer', exam_id=exam.id)


@trainer_required
def trainer_exam_list(request):
    """List all exams created by this trainer."""
    exams = Exam.objects.filter(created_by=request.user).select_related('batch')
    return render(request, 'exams/trainer_exam_list.html', {'exams': exams})


# ── Student Views ──────────────────────────────────────────────────────────


@student_required
def student_exam_list(request):
    """Student views upcoming and completed exams."""

    now = timezone.now()

    # Get student's active batches
    memberships = BatchMembership.objects.filter(
        student=request.user,
        is_active=True
    ).values_list('batch_id', flat=True)

    # Upcoming exams (future)
    upcoming_exams = Exam.objects.filter(
        batch_id__in=memberships,
        start_time__gt=now,
        is_published=True
    ).select_related('batch').order_by('start_time')
    
    # active exams(present)
    active_exams = Exam.objects.filter(
        batch_id__in=memberships,
        start_time__lte=now,
        end_time__gte=now,
        is_published=True
    ).select_related('batch').order_by('start_time')

    
    # Get student's attempts
    attempts = ExamAttempt.objects.filter(
        student=request.user
    ).select_related('exam', 'result')

    # Completed exams = only exams the student attempted
    completed_exams = Exam.objects.filter(
        id__in=attempts.values_list('exam_id', flat=True),
        is_published=True
    ).select_related('batch')

    # Create attempt map
    attempt_map = {a.exam_id: a for a in attempts}

    return render(request, 'exams/student_exam_list.html', {
        'upcoming_exams': upcoming_exams,
        'active_exams': active_exams,
        'completed_exams': completed_exams,
        'attempt_map': attempt_map,
        'now': now,
        'early_minutes': settings.EXAM_EARLY_ACCESS_MINUTES,
    })


@student_required
def exam_detail(request, exam_id):
    """Student views exam details before starting."""
    exam = get_object_or_404(Exam, id=exam_id)

    # Verify student belongs to exam's batch
    is_member = BatchMembership.objects.filter(
        student=request.user, batch=exam.batch, is_active=True
    ).exists()

    if not is_member:
        messages.error(request, 'You are not enrolled in this batch.')
        return redirect('exams:student_exam_list')

    now = timezone.now()
    from datetime import timedelta
    early_access = exam.start_time - timedelta(minutes=settings.EXAM_EARLY_ACCESS_MINUTES)
    can_access = now >= early_access
    is_over = now > exam.end_time

    # Check for existing attempt
    existing_attempt = ExamAttempt.objects.filter(
        student=request.user, exam=exam
    ).first()

    return render(request, 'exams/exam_detail.html', {
        'exam': exam,
        'can_access': can_access,
        'is_over': is_over,
        'existing_attempt': existing_attempt,
        'early_access_time': early_access,
    })


@student_required
def accept_terms(request, exam_id):
    """Student accepts terms and conditions before starting the exam."""
    exam = get_object_or_404(Exam, id=exam_id)

    # Verify access timing
    now = timezone.now()
    from datetime import timedelta
    early_access = exam.start_time - timedelta(minutes=settings.EXAM_EARLY_ACCESS_MINUTES)

    if now < early_access:
        messages.error(request, 'Exam is not yet accessible.')
        return redirect('exams:exam_detail', exam_id=exam.id)

    if now > exam.end_time:
        messages.error(request, 'Exam has ended.')
        return redirect('exams:student_exam_list')

    # Check if already attempted
    if ExamAttempt.objects.filter(student=request.user, exam=exam).exists():
        messages.warning(request, 'You have already attempted this exam.')
        return redirect('exams:student_exam_list')

    if request.method == 'POST':
        if request.POST.get('accept_terms') == 'on':
            # Create attempt
            attempt = ExamAttempt.objects.create(
                student=request.user,
                exam=exam,
                terms_accepted=True,
            )
            return redirect('exams:take_exam', exam_id=exam.id)
        else:
            messages.error(request, 'You must accept the terms and conditions.')

    return render(request, 'exams/accept_terms.html', {'exam': exam})


@student_required
def take_exam(request, exam_id):
    """Student takes the exam — main exam interface."""

    exam = get_object_or_404(Exam, id=exam_id)
    now = timezone.now()

    # 🔥 Ensure exam is within valid time window
    if now < exam.start_time:
        messages.warning(request, "Exam has not started yet.")
        return redirect("exams:student_exam_list")

    if now > exam.end_time:
        messages.error(request, "Exam has already ended.")
        return redirect("exams:student_exam_list")

    # 🔥 Get or Create Attempt
    attempt, created = ExamAttempt.objects.get_or_create(
        student=request.user,
        exam=exam,
        defaults={
            "status": ExamAttempt.IN_PROGRESS,
            "terms_accepted": True,
            "started_at": now
        }
    )

    # 🔥 Prevent reopening submitted exam
    if attempt.status != ExamAttempt.IN_PROGRESS:
        messages.warning(request, "Exam already submitted.")
        return redirect("exams:student_exam_list")

    # 🔥 Anti-Cheating Escalation (Auto Submit if warnings > 3)
    if attempt.warning_count >= 3:
        attempt.status = ExamAttempt.AUTO_SUBMITTED_MALPRACTICE
        attempt.submitted_at = now
        attempt.save()

        calculate_result(attempt)
        calculate_ranking(exam)

        messages.error(request, "Exam auto-submitted due to malpractice.")
        return redirect("exams:student_exam_list")

    # 🔥 Server-side Time Expiry Protection
    if now > exam.end_time:
        attempt.status = ExamAttempt.AUTO_SUBMITTED_TIMEOUT
        attempt.submitted_at = now
        attempt.save()

        calculate_result(attempt)
        calculate_ranking(exam)

        messages.info(request, "Exam time expired. Submitted automatically.")
        return redirect("exams:student_exam_list")

    # 🔥 Load Questions
    questions = exam.questions.prefetch_related('options').order_by('order')

    # 🔥 Load Existing Answers
    existing_answers = StudentAnswer.objects.filter(
        attempt=attempt
    ).select_related('selected_option')

    answer_map = {
        a.question_id: a.selected_option_id
        for a in existing_answers
    }

    # 🔥 Timer Calculation
    elapsed = (now - attempt.started_at).total_seconds()
    remaining_seconds = max(
        0,
        (exam.duration_minutes * 60) - int(elapsed)
    )

    # Cap by exam end time
    time_to_end = (exam.end_time - now).total_seconds()
    remaining_seconds = int(min(remaining_seconds, max(0, time_to_end)))

    return render(request, 'exams/take_exam.html', {
        'exam': exam,
        'attempt': attempt,
        'questions': questions,
        'answer_map': answer_map,
        'remaining_seconds': remaining_seconds,
    })


@student_required
@require_POST
def save_answer(request, exam_id):
    """AJAX: Save a student's answer for a specific question."""
    exam = get_object_or_404(Exam, id=exam_id)
    attempt = get_object_or_404(
        ExamAttempt, student=request.user, exam=exam, status=ExamAttempt.IN_PROGRESS
    )

    try:
        data = json.loads(request.body)
        question_id = data.get('question_id')
        option_id = data.get('option_id')

        question = get_object_or_404(Question, id=question_id, exam=exam)
        option = get_object_or_404(Option, id=option_id, question=question) if option_id else None

        answer, created = StudentAnswer.objects.update_or_create(
            attempt=attempt,
            question=question,
            defaults={'selected_option': option},
        )
        return JsonResponse({'status': 'saved', 'question_id': question_id})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


@student_required
@require_POST
def submit_exam(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)

    attempt = get_object_or_404(
        ExamAttempt,
        student=request.user,
        exam=exam
    )

    if attempt.status != ExamAttempt.IN_PROGRESS:
        messages.warning(request, "Exam already submitted.")
        return redirect("exams:student_exam_list")

    now = timezone.now()

    # 🔥 Enforce time
    if now > exam.end_time:
        attempt.status = ExamAttempt.AUTO_SUBMITTED_TIMEOUT
    else:
        attempt.status = ExamAttempt.SUBMITTED

    attempt.submitted_at = now
    attempt.save()

    # 🔥 DEBUG SAFETY CHECK
    if not attempt.answers.exists():
        messages.error(request, "No answers were saved.")
        return redirect("exams:student_exam_list")

    # 🔥 Calculate result
    calculate_result(attempt)

    # 🔥 Calculate ranking
    calculate_ranking(exam)

    messages.success(request, f'Exam "{exam.title}" submitted successfully.')
    return redirect('exams:student_exam_list')


@student_required
def view_result(request, exam_id):
    """Student views their result for a specific exam."""
    exam = get_object_or_404(Exam, id=exam_id)
    attempt = get_object_or_404(ExamAttempt, student=request.user, exam=exam)

    try:
        result = attempt.result
    except Result.DoesNotExist:
        result = None

    return render(request, 'exams/view_result.html', {
        'exam': exam,
        'attempt': attempt,
        'result': result,
    })
