from django.utils import timezone
from django.db import transaction
from .models import *

# 🔥 RESULT CALCULATION LOGIC
def calculate_result(attempt):
    exam = attempt.exam

    obtained_marks = 0
    total_marks = sum(q.marks for q in exam.questions.all())

    # 🔥 Use related_name directly
    for answer in attempt.answers.select_related("selected_option", "question"):
        if answer.selected_option and answer.selected_option.is_correct:
            obtained_marks += answer.question.marks

    percentage = (obtained_marks / total_marks * 100) if total_marks > 0 else 0
    is_pass = obtained_marks >= exam.passing_marks

    result, _ = Result.objects.update_or_create(
        attempt=attempt,
        defaults={
            "total_marks": total_marks,
            "obtained_marks": obtained_marks,
            "percentage": round(percentage, 2),
            "is_pass": is_pass,
        }
    )

    return result


# 🔥 RANKING LOGIC
def calculate_ranking(exam):
    """
    Assign ranks based on obtained marks (descending).
    """

    results = Result.objects.filter(
        attempt__exam=exam
    ).order_by('-obtained_marks', 'calculated_at')

    for index, result in enumerate(results, start=1):
        result.rank = index
        result.save(update_fields=["rank"])