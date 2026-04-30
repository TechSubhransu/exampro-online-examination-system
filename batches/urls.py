"""
Batches URL configuration.
"""
from django.urls import path
from batches import views

app_name = 'batches'

urlpatterns = [
    path('create/', views.create_batch, name='create_batch'),
    path('request-change/', views.request_batch_change, name='request_change'),
    path('manage-requests/', views.manage_batch_requests, name='manage_requests'),
    path('handle-request/<int:request_id>/<str:action>/', views.handle_batch_request, name='handle_request'),
    path('<int:batch_id>/students/', views.batch_students, name='batch_students'),
    path('<int:batch_id>/add-students/', views.add_students_to_batch, name='add_students'),
    path('<int:batch_id>/remove-student/<int:student_id>/', views.remove_student_from_batch, name='remove_student'),
    path('all/', views.all_batches, name='all_batches'),
]
