"""
Exam service layer — result calculation & ranking computation.
"""
from django.db.models import Sum
from exams.models import ExamAttempt, StudentAnswer, Result


def calculate_results(attempt):
    """
    Calculate and store the result for a given exam attempt.
    Checks each answer against the correct option and computes the score.
    """
    exam = attempt.exam
    answers = StudentAnswer.objects.filter(attempt=attempt).select_related(
        'question', 'selected_option'
    )

    total_marks = exam.total_marks
    obtained_marks = 0

    for answer in answers:
        if answer.selected_option and answer.selected_option.is_correct:
            obtained_marks += answer.question.marks

    percentage = (obtained_marks / total_marks * 100) if total_marks > 0 else 0
    is_pass = obtained_marks >= exam.passing_marks

    result, created = Result.objects.update_or_create(
        attempt=attempt,
        defaults={
            'total_marks': total_marks,
            'obtained_marks': obtained_marks,
            'percentage': round(percentage, 2),
            'is_pass': is_pass,
        }
    )
    return result


def compute_rankings(exam):
    """
    Compute and assign ranks for all completed attempts of an exam.
    Ranked by obtained_marks descending.
    """
    results = Result.objects.filter(
        attempt__exam=exam
    ).order_by('-obtained_marks', 'attempt__submitted_at')

    rank = 1
    for result in results:
        result.rank = rank
        result.save(update_fields=['rank'])
        rank += 1
