"""
Root URL configuration for exam_system project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from accounts.views import register_trainer

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('batches/', include('batches.urls', namespace='batches')),
    path('exams/', include('exams.urls', namespace='exams')),
    path('proctoring/', include('proctoring.urls', namespace='proctoring')),
    path('dashboard/', include('dashboard.urls', namespace='dashboard')),
    path('notifications/', include('notifications.urls', namespace='notifications')),
    # Trainer registration at /trainer
    path('trainer/', register_trainer, name='trainer_register'),
    # Root redirects to dashboard
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
