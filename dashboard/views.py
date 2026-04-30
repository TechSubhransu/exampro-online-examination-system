"""
Dashboard views — role-based dashboards for Student, Trainer, Admin.
Optimized & Production Ready Version
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q

from accounts.decorators import admin_required
from batches.models import Batch, BatchMembership, BatchChangeRequest
from exams.models import Exam, ExamAttempt, Result
from notifications.utils import send_notification_email

User = get_user_model()


# ─────────────────────────────────────────────────────────────
# HOME ROUTER
# ─────────────────────────────────────────────────────────────

@login_required
def home(request):
    if request.user.is_student:
        return student_dashboard(request)
    elif request.user.is_trainer:
        return trainer_dashboard(request)
    elif request.user.is_admin_user or request.user.is_superuser:
        return admin_dashboard(request)
    return redirect('accounts:login')


# ─────────────────────────────────────────────────────────────
# STUDENT DASHBOARD
# ─────────────────────────────────────────────────────────────

@login_required
def student_dashboard(request):
    user = request.user
    now = timezone.now()

    # Active memberships
    memberships = BatchMembership.objects.filter(
        student=user,
        is_active=True
    ).select_related('batch')

    batch_ids = memberships.values_list('batch_id', flat=True)

    # Upcoming Exams (Correct Logic)
    upcoming_exams = Exam.objects.filter(
        batch_id__in=batch_ids,
        start_time__gt=now
    ).select_related('batch').order_by('start_time')[:5]

    # Student Attempts (Only Submitted)
    attempts = ExamAttempt.objects.filter(
        student=user
    ).exclude(
        status=ExamAttempt.IN_PROGRESS
    ).select_related(
        'exam', 'exam__batch', 'result'
    ).order_by('-submitted_at')

    total_exams = attempts.count()
    passed = attempts.filter(result__is_pass=True).count()
    failed = total_exams - passed

    pending_requests = BatchChangeRequest.objects.filter(
        student=user,
        status=BatchChangeRequest.PENDING
    ).count()

    return render(request, 'dashboard/student_dashboard.html', {
        'memberships': memberships,
        'upcoming_exams': upcoming_exams,
        'attempts': attempts,
        'total_exams': total_exams,
        'passed': passed,
        'failed': failed,
        'pending_requests': pending_requests,
    })


# ─────────────────────────────────────────────────────────────
# TRAINER DASHBOARD
# ─────────────────────────────────────────────────────────────

@login_required
def trainer_dashboard(request):
    user = request.user

    batches = Batch.objects.filter(
        trainer=user,
        is_active=True
    ).annotate(
        member_count=Count('memberships', filter=Q(memberships__is_active=True))
    )

    exams = Exam.objects.filter(
        created_by=user
    ).select_related('batch').order_by('-start_time')[:10]

    pending_requests = BatchChangeRequest.objects.filter(
        to_batch__trainer=user,
        status=BatchChangeRequest.PENDING
    ).count()

    total_students = BatchMembership.objects.filter(
        batch__trainer=user,
        is_active=True
    ).count()

    recent_results = Result.objects.filter(
        attempt__exam__created_by=user
    ).select_related(
        'attempt__student',
        'attempt__exam'
    ).order_by('-calculated_at')[:10]

    return render(request, 'dashboard/trainer_dashboard.html', {
        'batches': batches,
        'exams': exams,
        'pending_requests': pending_requests,
        'total_students': total_students,
        'recent_results': recent_results,
    })


# ─────────────────────────────────────────────────────────────
# ADMIN DASHBOARD
# ─────────────────────────────────────────────────────────────

@admin_required
def admin_dashboard(request):

    total_students = User.objects.filter(
        role=User.STUDENT,
        is_active=True
    ).count()

    total_trainers = User.objects.filter(
        role=User.TRAINER,
        is_active=True
    ).count()

    total_batches = Batch.objects.filter(
        is_active=True
    ).count()

    total_exams = Exam.objects.count()

    pending_trainers = User.objects.filter(
        role=User.TRAINER,
        is_approved=False,
        is_active=True
    )

    recent_users = User.objects.order_by('-date_joined')[:10]


    return render(request, 'dashboard/admin_dashboard.html', {
        'total_students': total_students,
        'total_trainers': total_trainers,
        'total_batches': total_batches,
        'total_exams': total_exams,
        'pending_trainers': pending_trainers,
        'recent_users': recent_users,
    })


# ─────────────────────────────────────────────────────────────
# APPROVE / REJECT TRAINER
# ─────────────────────────────────────────────────────────────

@admin_required
def approve_trainer(request, user_id):
    trainer = get_object_or_404(User, id=user_id, role=User.TRAINER)
    trainer.is_approved = True
    trainer.save()

    send_notification_email(
        recipient_email=trainer.email,
        subject='Account Approved — Online Examination System',
        message=f'Dear {trainer.full_name},\n\nYour trainer account has been approved!',
        sender_user=request.user,
    )
    messages.success(request, f'Trainer "{trainer.full_name}" approved successfully.')
    return redirect('dashboard:home')


@admin_required
def reject_trainer(request, user_id):
    trainer = get_object_or_404(User, id=user_id, role=User.TRAINER)
    trainer.is_active = False
    trainer.save()

    send_notification_email(
        recipient_email=trainer.email,
        subject='Account Registration Rejected',
        message=f'Dear {trainer.full_name},\n\nYour registration has been rejected.',
        sender_user=request.user,
    )

    messages.success(request, f'Trainer "{trainer.full_name}" rejected successfully.')
    return redirect('dashboard:home')


# ─────────────────────────────────────────────────────────────
# ALL USERS (WITH SEARCH + FILTER)
# ─────────────────────────────────────────────────────────────

@admin_required
def all_users(request):
    role_filter = request.GET.get('role')
    search_query = request.GET.get('q')

    users = User.objects.all().order_by('-date_joined')

    if role_filter in ['student', 'trainer', 'admin']:
        users = users.filter(role=role_filter)

    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    return render(request, 'dashboard/all_users.html', {
        'users': users,
        'current_role_filter': role_filter,
        'search_query': search_query,
    })