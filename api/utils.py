import math
from django.utils import timezone
from datetime import timedelta
from .models import Evaluation, Submission

# -----------------------------
#   دوال حساب المقاييس
# -----------------------------

# 1. الالتزام بالمواعيد
def calc_adherence_score(submission):
    if not submission.submitted_at or not submission.task.deadline:
        return 0

    total_duration = submission.task.deadline - submission.start_time
    time_left = submission.task.deadline - submission.submitted_at
    
    total_seconds = total_duration.total_seconds()
    left_seconds = time_left.total_seconds()

    if left_seconds <= 0:
        return 0 

    ratio = left_seconds / total_seconds

    flexible_score = 5 + (3 * math.pow(ratio, 0.5))

    return round(flexible_score, 2)

# 2. احترافية الانسحاب
def calc_professional_withdrawal_score(submission, user_profile):
    if submission.status == 'expired':
        return 0  

    if submission.status == 'withdrawn' and submission.start_time:
        total_time = (submission.task.deadline - submission.start_time).total_seconds()
        time_until_withdrawal = (timezone.now() - submission.start_time).total_seconds()

        if total_time <= 0: return 0
        
        usage_ratio = time_until_withdrawal / total_time
        base_score = 10 * (1 - usage_ratio)

        withdrawal_count = Submission.objects.filter(
            user=user_profile.user, 
            status='withdrawn'
        ).count()
        penalty_factor = max(0.5, 1 - (withdrawal_count * 0.1)) 
        
        final_score = base_score * penalty_factor
        return round(max(1.0, final_score), 2)

    return 0

# 3. سرعة الإنجاز
def calc_completion_speed(submission):
    if not (submission.submitted_at and submission.start_time and submission.task.estimated_time):
        return 0
        
    actual_seconds = (submission.submitted_at - submission.start_time).total_seconds()
    estimated_seconds = submission.task.estimated_time.total_seconds()

    if estimated_seconds <= 0: return 0

    ratio = actual_seconds / estimated_seconds

    ideal_ratio = 0.9 
    
    deviation = abs(ratio - ideal_ratio)

    if 0.7 <= ratio <= 1.0:
        score = 10 - (deviation * 2) 
    elif ratio < 0.7:
        score = max(5, 9 * ratio) 
    else:
        score = max(4, 10 / ratio)

    return round(score, 2)

# 4. المثابرة
def calc_persistence_index(submission):
    return getattr(submission, 'draft_saves_count', 0)
    


# -----------------------------
#   دالة تجميع وتخزين المقاييس
# -----------------------------
def calculate_behavioral_metrics(submission):
    evaluation, created = Evaluation.objects.get_or_create(submission=submission)
    
    evaluation.adherence_score = calc_adherence_score(submission)
    evaluation.withdrawal_score = calc_professional_withdrawal_score(submission, submission.user.profile if hasattr(submission.user, 'profile') else None)
    evaluation.completion_speed_ratio = calc_completion_speed(submission)
    evaluation.persistence_index = calc_persistence_index(submission)

    scores = [
        evaluation.adherence_score or 0,
        evaluation.withdrawal_score or 0,
        evaluation.completion_speed_ratio or 0
    ]
    evaluation.soft_score = sum(scores)

    evaluation.soft_skills_details = {
        'adherence': evaluation.adherence_score,
        'speed': evaluation.completion_speed_ratio,
        'persistence': evaluation.persistence_index,
        'withdrawal': evaluation.withdrawal_score
    }

    evaluation.save()
    return evaluation       

