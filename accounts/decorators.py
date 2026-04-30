"""
Role-based access control decorators.
"""
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required


def role_required(allowed_roles):
    """Decorator that restricts view access to specific roles."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role in allowed_roles:
                # Trainers must also be approved
                if request.user.role == 'trainer' and not request.user.is_approved:
                    messages.warning(request, 'Your account is pending admin approval.')
                    return redirect('accounts:login')
                return view_func(request, *args, **kwargs)
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('dashboard:home')
        return wrapper
    return decorator


def student_required(view_func):
    """Only authenticated students can access this view."""
    return role_required(['student'])(view_func)


def trainer_required(view_func):
    """Only approved trainers can access this view."""
    return role_required(['trainer'])(view_func)


def admin_required(view_func):
    """Only admin users can access this view."""
    return role_required(['admin'])(view_func)
