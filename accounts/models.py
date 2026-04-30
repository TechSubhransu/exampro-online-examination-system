"""
Accounts models — Custom User, Student/Trainer profiles, OTP.
"""
import random
from django.conf import settings
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone
from datetime import timedelta

class CustomUserManager(BaseUserManager):
    """Manager for CustomUser that supports email-based creation."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email address is required')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', CustomUser.ADMIN)
        extra_fields.setdefault('is_approved', True)
        return self.create_user(email, password, **extra_fields)


# Custom User model with email/phone login and role-based access control.
class CustomUser(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model supporting login via email or phone number.
    Roles: student, trainer, admin.
    """
    STUDENT = 'student'
    TRAINER = 'trainer'
    ADMIN = 'admin'
    ROLE_CHOICES = [
        (STUDENT, 'Student'),
        (TRAINER, 'Trainer'),
        (ADMIN, 'Admin'),
    ]

    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, unique=True, blank=True, null=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=STUDENT)

    # Approval & verification flags
    is_approved = models.BooleanField(default=True, help_text='Trainers require admin approval')
    is_phone_verified = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)

    # Django auth fields
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    
    # Login security fields
    failed_login_attempts = models.PositiveIntegerField(default=0)
    account_locked_until = models.DateTimeField(null=True, blank=True)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['phone']),
            models.Index(fields=['role']),
        ]

    def __str__(self):
        return f'{self.first_name} {self.last_name} ({self.email})'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    @property
    def is_student(self):
        return self.role == self.STUDENT

    @property
    def is_trainer(self):
        return self.role == self.TRAINER

    @property
    def is_admin_user(self):
        return self.role == self.ADMIN


# Relationsip CustomUser (1) ---- (1) StudentProfile
class StudentProfile(models.Model):
    """Extended profile for students."""
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='student_profile')
    roll_number = models.CharField(max_length=30, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'student_profiles'

    def __str__(self):
        return f'Student: {self.user.full_name}'


# Relationship CustomUser (1) ---- (1) TrainerProfile
class TrainerProfile(models.Model):
    """Extended profile for trainers."""
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='trainer_profile')
    specialization = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'trainer_profiles'

    def __str__(self):
        return f'Trainer: {self.user.full_name}'


class OTP(models.Model):
    """Stores OTPs for phone verification and login."""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='otps')
    otp_code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=20, choices=[
        ('phone_verify', 'Phone Verification'),
        ('login', 'Login'),
    ])
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = 'otps'
        ordering = ['-created_at']

    def __str__(self):
        return f'OTP for {self.user.email} — {self.purpose}'

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    @staticmethod
    def generate_otp():
        """Generate a 6-digit OTP code."""
        return str(random.randint(100000, 999999))
    
    
# Model to track login attempts for security purposes (e.g., blocking after multiple failed attempts).
class LoginAttempt(models.Model):
    identifier = models.CharField(max_length=255)  # email or phone
    ip_address = models.GenericIPAddressField()
    failed_attempts = models.PositiveIntegerField(default=0)
    last_attempt = models.DateTimeField(auto_now=True)
    is_blocked = models.BooleanField(default=False)
    blocked_until = models.DateTimeField(null=True, blank=True)

    def block(self):
        self.is_blocked = True
        self.blocked_until = timezone.now() + timedelta(minutes=15)
        self.save()

    def reset(self):
        self.failed_attempts = 0
        self.is_blocked = False
        self.blocked_until = None
        self.save()

    def is_currently_blocked(self):
        if self.is_blocked and self.blocked_until:
            if timezone.now() < self.blocked_until:
                return True
            else:
                # Auto-unblock after time expires
                self.reset()
                return False
        return False

    def __str__(self):
        return f"{self.identifier} - {self.ip_address}"
    
    
