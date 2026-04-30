"""
Exams URL configuration.
"""
from django.urls import path
from exams import views

app_name = 'exams'

urlpatterns = [
    # Trainer
    path('create/', views.create_exam, name='create_exam'),
    path('<int:exam_id>/add-questions/', views.add_questions, name='add_questions'),
    path('trainer-list/', views.trainer_exam_list, name='trainer_exam_list'),
    path('<int:exam_id>/results/', views.exam_results_trainer, name='exam_results_trainer'),
    path('<int:exam_id>/publish/', views.publish_results, name='publish_results'),
    path('<int:exam_id>/send-results/', views.send_results_email, name='send_results_email'),

    # Student
    path('my-exams/', views.student_exam_list, name='student_exam_list'),
    path('<int:exam_id>/detail/', views.exam_detail, name='exam_detail'),
    path('<int:exam_id>/terms/', views.accept_terms, name='accept_terms'),
    path('<int:exam_id>/take/', views.take_exam, name='take_exam'),
    path('<int:exam_id>/save-answer/', views.save_answer, name='save_answer'),
    path('<int:exam_id>/submit/', views.submit_exam, name='submit_exam'),
    path('<int:exam_id>/my-result/', views.view_result, name='view_result'),
]
