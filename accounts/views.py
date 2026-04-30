"""
Accounts views — Registration, Login, OTP, Password management.
"""
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from datetime import timedelta

from accounts.forms import (
    StudentRegistrationForm, TrainerRegistrationForm,
    LoginForm, OTPForm, ForgotPasswordForm, ChangePasswordForm,
)
from accounts.models import OTP
from notifications.utils import send_notification_email

User = get_user_model()


def register_student(request):
    """Student registration view."""
    if request.user.is_authenticated:
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Registration successful! Please login.')
            return redirect('accounts:login')
    else:
        form = StudentRegistrationForm()

    return render(request, 'accounts/register_student.html', {'form': form})

def register_trainer(request):
    """Trainer registration view — pending admin approval."""
    if request.user.is_authenticated:
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = TrainerRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.info(
                request,
                'Registration submitted! You will be notified once an admin approves your account.'
            )
            return redirect('accounts:login')
    else:
        form = TrainerRegistrationForm()

    return render(request, 'accounts/register_trainer.html', {'form': form})


MAX_LOGIN_ATTEMPTS = 5
LOCK_TIME = 15  # minutes


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')

    form = LoginForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        identifier = form.cleaned_data['identifier']
        password = form.cleaned_data['password']

        user_obj = (
            User.objects.filter(email=identifier).first()
            or User.objects.filter(phone=identifier).first()
        )

        # 🚨 If user exists, check lock
        if user_obj:
            if user_obj.account_locked_until:
                if timezone.now() < user_obj.account_locked_until:
                    messages.error(
                        request,
                        "Account locked due to multiple failed attempts. Try later."
                    )
                    return render(request, 'accounts/login.html', {'form': form})
                else:
                    # Auto unlock
                    user_obj.failed_login_attempts = 0
                    user_obj.account_locked_until = None
                    user_obj.save()

        # Authenticate
        user = authenticate(
            request,
            username=user_obj.email if user_obj else identifier,
            password=password
        )

        if user is None:
            if user_obj:
                user_obj.failed_login_attempts += 1

                if user_obj.failed_login_attempts >= MAX_LOGIN_ATTEMPTS:
                    user_obj.account_locked_until = (
                        timezone.now() + timedelta(minutes=LOCK_TIME)
                    )
                    messages.error(
                        request,
                        "Too many failed attempts. Account locked for 15 minutes."
                    )
                else:
                    remaining = MAX_LOGIN_ATTEMPTS - user_obj.failed_login_attempts
                    messages.error(
                        request,
                        f"Invalid credentials. {remaining} attempts remaining."
                    )

                user_obj.save()
            else:
                messages.error(request, "Invalid credentials.")

        else:
            # Reset on success
            user.failed_login_attempts = 0
            user.account_locked_until = None
            user.save()

            # login(request, user)
            login(request, user)
            messages.success(request, f'Welcome, {user.full_name}!')
            return redirect('dashboard:home')
    return render(request, 'accounts/login.html', {'form': form})

def logout_view(request):
    """Log out the current user."""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('accounts:login')


def send_otp_view(request):
    """Send OTP for phone verification (mock implementation)."""
    if request.method == 'POST':
        phone = request.POST.get('phone')
        purpose = request.POST.get('purpose', 'phone_verify')
        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            messages.error(request, 'No account found with this phone number.')
            return redirect('accounts:login')

        # Generate and store OTP
        otp_code = OTP.generate_otp()
        OTP.objects.create(
            user=user,
            otp_code=otp_code,
            purpose=purpose,
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        # In production, this would send via SMS gateway
        # For development, we print to console
        print(f'[OTP] Code for {phone}: {otp_code}')
        messages.info(request, f'OTP sent to {phone}. (Check console in development.)')
        request.session['otp_user_id'] = user.id
        request.session['otp_purpose'] = purpose
        return redirect('accounts:verify_otp')

    return render(request, 'accounts/send_otp.html')


def verify_otp_view(request):
    """Verify OTP code entered by the user."""
    user_id = request.session.get('otp_user_id')
    purpose = request.session.get('otp_purpose', 'phone_verify')

    if not user_id:
        messages.error(request, 'Session expired. Please try again.')
        return redirect('accounts:login')

    if request.method == 'POST':
        form = OTPForm(request.POST)
        if form.is_valid():
            otp_code = form.cleaned_data['otp_code']
            try:
                otp = OTP.objects.filter(
                    user_id=user_id,
                    otp_code=otp_code,
                    purpose=purpose,
                    is_used=False,
                ).latest('created_at')

                if otp.is_expired:
                    messages.error(request, 'OTP has expired. Please request a new one.')
                else:
                    otp.is_used = True
                    otp.save()

                    user = User.objects.get(id=user_id)
                    if purpose == 'phone_verify':
                        user.is_phone_verified = True
                        user.save()
                        messages.success(request, 'Phone verified successfully!')
                    elif purpose == 'login':
                        login(request, user)
                        messages.success(request, f'Welcome, {user.full_name}!')
                        return redirect('dashboard:home')

                    # Clean session
                    del request.session['otp_user_id']
                    del request.session['otp_purpose']
                    return redirect('accounts:login')

            except OTP.DoesNotExist:
                messages.error(request, 'Invalid OTP. Please try again.')
    else:
        form = OTPForm()

    return render(request, 'accounts/verify_otp.html', {'form': form})


def forgot_password_view(request):
    """Send password reset link via email."""
    if request.method == 'POST':
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                # Generate reset token
                token = default_token_generator.make_token(user)
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                reset_url = request.build_absolute_uri(f'/accounts/reset-password/{uid}/{token}/')

                send_notification_email(
                    recipient_email=email,
                    subject='Password Reset — Online Examination System',
                    message=(
                        f'Dear {user.full_name},\n\n'
                        f'Click the link below to reset your password:\n'
                        f'{reset_url}\n\n'
                        f'This link will expire in 24 hours.\n'
                        f'If you did not request this, please ignore this email.'
                    ),
                )
                messages.success(request, 'Password reset link sent to your email.')
            except User.DoesNotExist:
                # Don't reveal whether email exists
                messages.success(request, 'If this email is registered, a reset link has been sent.')
            return redirect('accounts:login')
    else:
        form = ForgotPasswordForm()

    return render(request, 'accounts/forgot_password.html', {'form': form})


def reset_password_view(request, uidb64, token):
    """Reset password using the token from email."""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            password = request.POST.get('new_password')
            confirm = request.POST.get('confirm_password')
            if password and password == confirm:
                user.set_password(password)
                user.save()
                messages.success(request, 'Password reset successful! Please login.')
                return redirect('accounts:login')
            else:
                messages.error(request, 'Passwords do not match.')
        return render(request, 'accounts/reset_password.html', {'valid_link': True})
    else:
        messages.error(request, 'Invalid or expired reset link.')
        return render(request, 'accounts/reset_password.html', {'valid_link': False})


@login_required
def change_password_view(request):
    """Change password while logged in."""
    if request.method == 'POST':
        form = ChangePasswordForm(request.POST)
        if form.is_valid():
            if request.user.check_password(form.cleaned_data['current_password']):
                request.user.set_password(form.cleaned_data['new_password'])
                request.user.save()
                messages.success(request, 'Password changed successfully! Please login again.')
                return redirect('accounts:login')
            else:
                messages.error(request, 'Current password is incorrect.')
    else:
        form = ChangePasswordForm()

    return render(request, 'accounts/change_password.html', {'form': form})
