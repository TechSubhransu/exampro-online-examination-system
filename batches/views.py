"""
Batches views — batch management, membership, change requests.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from accounts.decorators import student_required, trainer_required, admin_required
from accounts.models import CustomUser
from batches.models import Batch, BatchMembership, BatchChangeRequest

# ────────────────────────────────────────────────────
#  CREATE BATCH (Trainer / Admin)
# ────────────────────────────────────────────────────

@login_required
def create_batch(request):
    """Trainer or Admin creates a new batch, optionally adding students."""
    if request.user.role not in ('trainer', 'admin'):
        messages.error(request, 'You do not have permission to create batches.')
        return redirect('dashboard:home')

    # All students available for adding
    all_students = CustomUser.objects.filter(role='student', is_active=True)

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        student_ids = request.POST.getlist('students')

        if not name:
            messages.error(request, 'Batch name is required.')
        elif Batch.objects.filter(name=name).exists():
            messages.error(request, f'A batch named "{name}" already exists.')
        else:
            batch = Batch.objects.create(
                name=name,
                description=description,
                trainer=request.user if request.user.role == 'trainer' else None,
            )
            # Add selected students to the batch
            if student_ids:
                students = CustomUser.objects.filter(id__in=student_ids, role='student')
                for student in students:
                    BatchMembership.objects.get_or_create(
                        student=student,
                        batch=batch,
                        defaults={'is_active': True},
                    )
            messages.success(request, f'Batch "{name}" created with {len(student_ids)} student(s)!')
            return redirect('dashboard:home')

    return render(request, 'batches/create_batch.html', {
        'all_students': all_students,
    })


# ────────────────────────────────────────────────────
#  ADD STUDENTS TO BATCH (Trainer / Admin)
# ────────────────────────────────────────────────────

@login_required
def add_students_to_batch(request, batch_id):
    """Trainer or Admin adds students to a specific batch."""
    if request.user.role == 'trainer':
        batch = get_object_or_404(Batch, id=batch_id, trainer=request.user)
    elif request.user.role == 'admin':
        batch = get_object_or_404(Batch, id=batch_id)
    else:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')

    # Current members
    current_member_ids = BatchMembership.objects.filter(
        batch=batch, is_active=True
    ).values_list('student_id', flat=True)

    # Students not yet in this batch
    available_students = CustomUser.objects.filter(
        role='student', is_active=True
    ).exclude(id__in=current_member_ids)

    # Current members for display
    current_members = BatchMembership.objects.filter(
        batch=batch, is_active=True
    ).select_related('student')

    if request.method == 'POST':
        student_ids = request.POST.getlist('students')
        if student_ids:
            students = CustomUser.objects.filter(id__in=student_ids, role='student')
            added = 0
            for student in students:
                _, created = BatchMembership.objects.get_or_create(
                    student=student,
                    batch=batch,
                    defaults={'is_active': True},
                )
                if created:
                    added += 1
            messages.success(request, f'{added} student(s) added to "{batch.name}".')
        else:
            messages.warning(request, 'No students selected.')
        return redirect('batches:add_students', batch_id=batch.id)

    return render(request, 'batches/add_students.html', {
        'batch': batch,
        'available_students': available_students,
        'current_members': current_members,
    })


@login_required
def remove_student_from_batch(request, batch_id, student_id):
    """Trainer or Admin removes a student from a batch."""
    if request.user.role == 'trainer':
        batch = get_object_or_404(Batch, id=batch_id, trainer=request.user)
    elif request.user.role == 'admin':
        batch = get_object_or_404(Batch, id=batch_id)
    else:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')

    membership = get_object_or_404(BatchMembership, batch=batch, student_id=student_id, is_active=True)
    membership.is_active = False
    membership.save()
    messages.success(request, f'Student removed from "{batch.name}".')
    return redirect('batches:add_students', batch_id=batch.id)


# ────────────────────────────────────────────────────
#  STUDENT: REQUEST BATCH CHANGE / JOIN
# ────────────────────────────────────────────────────

@student_required
def request_batch_change(request):
    """Student requests to join a batch (or change current batch)."""
    current_membership = BatchMembership.objects.filter(
        student=request.user, is_active=True
    ).select_related('batch').first()

    # Check for pending requests
    pending = BatchChangeRequest.objects.filter(
        student=request.user, status=BatchChangeRequest.PENDING
    ).exists()

    if pending:
        messages.warning(request, 'You already have a pending batch request.')
        return redirect('dashboard:home')

    # Available batches (exclude current if exists)
    available_batches = Batch.objects.filter(is_active=True)
    if current_membership:
        available_batches = available_batches.exclude(id=current_membership.batch.id)

    if request.method == 'POST':
        to_batch_id = request.POST.get('to_batch')
        reason = request.POST.get('reason', '')
        try:
            to_batch = Batch.objects.get(id=to_batch_id, is_active=True)
            BatchChangeRequest.objects.create(
                student=request.user,
                from_batch=current_membership.batch if current_membership else None,
                to_batch=to_batch,
                reason=reason,
            )
            messages.success(request, f'Batch change request submitted for "{to_batch.name}".')
            return redirect('dashboard:home')
        except Batch.DoesNotExist:
            messages.error(request, 'Invalid batch selected.')

    return render(request, 'batches/request_change.html', {
        'current_batch': current_membership.batch if current_membership else None,
        'available_batches': available_batches,
    })


# ────────────────────────────────────────────────────
#  MANAGE BATCH REQUESTS (Trainer / Admin)
# ────────────────────────────────────────────────────

@login_required
def manage_batch_requests(request):
    """Trainer or Admin views batch change requests."""
    if request.user.role == 'trainer':
        trainer_batches = Batch.objects.filter(trainer=request.user)
        pending_requests = BatchChangeRequest.objects.filter(
            to_batch__in=trainer_batches,
            status=BatchChangeRequest.PENDING,
        ).select_related('student', 'from_batch', 'to_batch')
    elif request.user.role == 'admin':
        pending_requests = BatchChangeRequest.objects.filter(
            status=BatchChangeRequest.PENDING,
        ).select_related('student', 'from_batch', 'to_batch')
    else:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')

    return render(request, 'batches/manage_requests.html', {
        'pending_requests': pending_requests,
    })


@login_required
def handle_batch_request(request, request_id, action):
    """Approve or reject a batch change request (Trainer or Admin)."""
    batch_request = get_object_or_404(BatchChangeRequest, id=request_id)

    # Permission check
    if request.user.role == 'trainer':
        if batch_request.to_batch.trainer != request.user:
            messages.error(request, 'You do not have permission to handle this request.')
            return redirect('batches:manage_requests')
    elif request.user.role != 'admin':
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')

    if action == 'approve':
        # Deactivate old membership if exists
        if batch_request.from_batch:
            BatchMembership.objects.filter(
                student=batch_request.student,
                batch=batch_request.from_batch,
            ).update(is_active=False)

        # Create new membership
        BatchMembership.objects.get_or_create(
            student=batch_request.student,
            batch=batch_request.to_batch,
            defaults={'is_active': True},
        )

        batch_request.status = BatchChangeRequest.APPROVED
        batch_request.reviewed_by = request.user
        batch_request.reviewed_at = timezone.now()
        batch_request.save()
        messages.success(request, f'Batch request approved for {batch_request.student.full_name}.')

    elif action == 'reject':
        batch_request.status = BatchChangeRequest.REJECTED
        batch_request.reviewed_by = request.user
        batch_request.reviewed_at = timezone.now()
        batch_request.save()
        messages.info(request, f'Batch request rejected for {batch_request.student.full_name}.')

    return redirect('batches:manage_requests')


# ────────────────────────────────────────────────────
#  BATCH STUDENTS VIEW (Trainer / Admin)
# ────────────────────────────────────────────────────

@login_required
def batch_students(request, batch_id):
    """View all students in a specific batch."""
    if request.user.role == 'trainer':
        batch = get_object_or_404(Batch, id=batch_id, trainer=request.user)
    elif request.user.role == 'admin':
        batch = get_object_or_404(Batch, id=batch_id)
    else:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')

    memberships = BatchMembership.objects.filter(
        batch=batch, is_active=True
    ).select_related('student')

    return render(request, 'batches/batch_students.html', {
        'batch': batch,
        'memberships': memberships,
    })


@admin_required
def all_batches(request):
    """Admin: view all batches in the system."""
    batches = Batch.objects.all().select_related('trainer')
    return render(request, 'batches/all_batches.html', {'batches': batches})
