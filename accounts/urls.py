"""
Accounts URL configuration.
"""
from django.urls import path
from accounts import views

app_name = 'accounts'

urlpatterns = [
    # Registration
    path('register/student/', views.register_student, name='register_student'),
    path('register/trainer/', views.register_trainer, name='register_trainer'),

    # Login / Logout
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # OTP
    path('send-otp/', views.send_otp_view, name='send_otp'),
    path('verify-otp/', views.verify_otp_view, name='verify_otp'),

    # Password management
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('reset-password/<uidb64>/<token>/', views.reset_password_view, name='reset_password'),
    path('change-password/', views.change_password_view, name='change_password'),
]
