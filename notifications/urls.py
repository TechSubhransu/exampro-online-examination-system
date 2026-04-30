"""
Notifications views & URL configuration.
"""
from django.urls import path

app_name = 'notifications'

# Notifications are handled via utils.py and signals.
# This URL file exists for the namespace registration.
urlpatterns = []
