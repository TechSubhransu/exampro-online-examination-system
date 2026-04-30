"""
Batches models — Batch, Membership, Change Requests.
"""
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError



# Trainer  ←→ Batch : One trainer can manage multiple batches, but each batch has only one trainer.
class Batch(models.Model):
    """A batch/group of students managed by a trainer."""
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    trainer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='managed_batches',
        limit_choices_to={'role': 'trainer'},
    )
     # 🔥 NEW FIELD
    max_students = models.PositiveIntegerField(default=30)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'batches'
        verbose_name_plural = 'batches'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def student_count(self):
        return self.memberships.filter(is_active=True).count()
    
    # 🔥 Helper method for validation
    def has_space(self):
        return self.student_count < self.max_students


# Student  ←→ Batch : Many students can join one batch.
class BatchMembership(models.Model):
    """Links a student to a batch."""
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='batch_memberships',
        limit_choices_to={'role': 'student'},
    )
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='memberships')
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'batch_memberships'
        unique_together = ['student', 'batch']
        indexes = [
            models.Index(fields=['student', 'is_active']),
        ]

    def __str__(self):
        return f'{self.student.full_name} → {self.batch.name}'

    # 🔥 MAIN VALIDATION LOGIC
    def clean(self):

        # 1️⃣ Prevent multiple active batches
        if self.is_active:
            active_membership = BatchMembership.objects.filter(
                student=self.student,
                is_active=True
            ).exclude(pk=self.pk)

            if active_membership.exists():
                raise ValidationError(
                    "Student can only be enrolled in one active batch at a time."
                )

        # 2️⃣ Prevent over capacity
        if self.batch and self.is_active:
            if not self.batch.has_space():
                raise ValidationError(
                    f"Batch '{self.batch.name}' is full. Maximum capacity reached."
                )

    # 🔥 Ensure clean() is always called
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

# Student requests: Batch A → Batch B : Admin reviews → Approve/Reject
class BatchChangeRequest(models.Model):
    """Request from a student to join another batch."""
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (APPROVED, 'Approved'),
        (REJECTED, 'Rejected'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='batch_change_requests',
    )
    from_batch = models.ForeignKey(Batch, on_delete=models.CASCADE, null=True, blank=True, related_name='outgoing_requests')
    to_batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='incoming_requests')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    reason = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='reviewed_batch_requests',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'batch_change_requests'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student.full_name}: {self.from_batch.name} → {self.to_batch.name} ({self.status})'
