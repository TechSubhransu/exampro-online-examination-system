"""
Dashboard URL configuration.
"""
from django.urls import path
from dashboard import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('approve-trainer/<int:user_id>/', views.approve_trainer, name='approve_trainer'),
    path('reject-trainer/<int:user_id>/', views.reject_trainer, name='reject_trainer'),
    path('all-users/', views.all_users, name='all_users'),
]
