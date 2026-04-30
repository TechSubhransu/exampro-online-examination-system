"""
Proctoring URL configuration.
"""
from django.urls import path
from proctoring import views

app_name = 'proctoring'

urlpatterns = [
    path('report-warning/', views.report_warning, name='report_warning'),
]
