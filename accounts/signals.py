"""
Accounts signals — auto-create profiles & send approval emails.
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from accounts.models import CustomUser, StudentProfile, TrainerProfile


@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    """Auto-create the appropriate profile when a user is created."""
    if created:
        if instance.role == CustomUser.STUDENT:
            StudentProfile.objects.get_or_create(user=instance)
        elif instance.role == CustomUser.TRAINER:
            TrainerProfile.objects.get_or_create(user=instance)


@receiver(post_save, sender=CustomUser)
def send_trainer_approval_email(sender, instance, created, **kwargs):
    """When a trainer registers, notify admin for approval."""
    if created and instance.role == CustomUser.TRAINER:
        from notifications.utils import send_notification_email
        send_notification_email(
            recipient_email=settings.ADMIN_EMAIL,
            subject='New Trainer Registration — Approval Required',
            message=(
                f'A new trainer has registered and requires your approval.\n\n'
                f'Name: {instance.full_name}\n'
                f'Email: {instance.email}\n\n'
                f'Please log in to the admin dashboard to approve or reject this registration.'
            ),
            sender_user=None,
        )
