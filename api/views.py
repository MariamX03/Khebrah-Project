import json, requests, re, os
import google.generativeai as genai
import time 
import threading
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from datetime import timedelta

from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
from django.db.models import Q, Avg, Sum, Count
from django.http import HttpResponse, JsonResponse
from django.conf import settings

from rest_framework import viewsets, request
from .models import User, Task, Submission, Evaluation, GraduateProfile, Skill, Education, ExternalProject, Interest
from .serializers import UserSerializer, TaskSerializer, SubmissionSerializer

from dotenv import load_dotenv

# تحميل المتغيرات من ملف .env
load_dotenv()

# -----------------------------------------
# -----------------------------------------

@login_required
def home_view(request):
    """توجيه المستخدم بناءً على دوره"""
    if request.user.is_superuser or request.user.role == 'admin':
        return redirect('/admin/')
    elif request.user.role == 'company':
        return redirect('dashboard')
    elif request.user.role == 'graduate':
        return redirect('task_list')
    return redirect('landing_page')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, "خطأ في الإيميل أو كلمة المرور")
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('landing_page')

# -----------------------------------------
# 2. تسجيل الحسابات
# -----------------------------------------

def graduate_register(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email').strip().lower()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        # التحقق من قوة كلمة المرور (قواعد Django الجاهزة)
        #try:
        #    validate_password(password)
        #except ValidationError as e:
        #    for error in e.messages:
        #        messages.error(request, error)
        #    return render(request, 'graduate_register.html')
        
        if password != confirm_password:
            messages.error(request, "كلمات المرور غير متطابقة")
            return render(request, 'graduate_register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, "هذا البريد الإلكتروني مسجل مسبقاً")
            return render(request, 'graduate_register.html')

        try:
            User.objects.create_user(
                username=email, email=email, password=password,
                first_name=first_name, last_name=last_name, role='graduate'
            )
            messages.success(request, "تم إنشاء حسابك بنجاح!")
            return redirect('login')
        except Exception as e:
            messages.error(request, f"حدث خطأ: {e}")
    return render(request, 'graduate_register.html')

def company_register(request):
    if request.method == 'POST':
        company_name = request.POST.get('company_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, "كلمات المرور غير متطابقة")
            return render(request, 'company_register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, "هذا البريد الإلكتروني مسجل مسبقاً")
            return render(request, 'company_register.html')

        try:
            User.objects.create_user(
                username=email, email=email, password=password,
                first_name=company_name, role='company'
            )
            messages.success(request, "تم تسجيل شركتكم بنجاح!")
            return redirect('login')
        except Exception as e:
            messages.error(request, f"حدث خطأ: {e}")
    return render(request, 'company_register.html')

# -----------------------------------------
# 3. وظائف الشركة (الداشبورد وإدارة المهام)
# -----------------------------------------

@login_required
def dashboard_view(request):
    if request.user.role != 'company':
        return redirect('home')

    # 1. المهام النشطة
    active_tasks_count = Task.objects.filter(created_by=request.user, is_deleted=False).count()
    
    # 2. إجمالي المتقدمين
    applicants_count = Submission.objects.filter(task__created_by=request.user).count()
    
    # 3. طلبات مكتملة (التي تم تقييمها)
    completed_tasks = Evaluation.objects.filter(submission__task__created_by=request.user).count()
    
    # 4. متوسط جودة الأداء (حساب متوسط الدرجات التقنية)
    avg_perf = Evaluation.objects.filter(submission__task__created_by=request.user).aggregate(Avg('technical_score'))['technical_score__avg']
    avg_performance = f"{int(avg_perf)}%" if avg_perf else "--"

    # 5. توصيات الذكاء الاصطناعي (أعلى 3 خريجين لم يتقدموا لمهام هذه الشركة)
    recommendations = User.objects.filter(role='graduate').exclude(
        submissions__task__created_by=request.user
    ).distinct()[:3]

    # 6. أحدث العمليات (آخر 5 تقييمات تمت)
    activities = Evaluation.objects.filter(submission__task__created_by=request.user).select_related('submission__user', 'submission__task').order_by('-id')[:5]

    context = {
        'active_tasks_count': active_tasks_count,
        'applicants_count': applicants_count,
        'completed_tasks': completed_tasks,
        'avg_performance': avg_performance,
        'recommendations': recommendations,
        'activities': activities,
    }
    return render(request, 'company/dashboard.html', context)

@login_required
def manage_tasks_view(request):
    if request.user.role != 'company': 
        return redirect('home')
    
    # 1. جلب المهام
    tasks_list = Task.objects.filter(created_by=request.user, is_deleted=False).order_by('-created_at')
    
    # 2. إعداد الترقيم (5 مهام لكل صفحة)
    paginator = Paginator(tasks_list, 10) 
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # 3. نرسل page_obj بدلاً من tasks
    return render(request, 'company/manage_tasks.html', {'tasks': page_obj})

@login_required
def create_task_view(request, task_id=None):
    task = None
    if task_id:
        task = get_object_or_404(Task, id=task_id, created_by=request.user)

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        task_type = request.POST.get('task_type')
        deadline = request.POST.get('deadline') or None
        difficulty = request.POST.get('difficulty')
        task_file = request.FILES.get('task_file')
        estimated_time = request.POST.get('estimated_time')
        estimated_time_raw = request.POST.get('estimated_time')

        formatted_duration = None
        if estimated_time_raw:
            try:
                # نفترض أن المستخدم أدخل القيمة بصيغة ساعات:دقائق
                hours, minutes = map(int, estimated_time_raw.split(':'))
                formatted_duration = timedelta(hours=hours, minutes=minutes)
            except (ValueError, TypeError):
                # في حال أدخل المستخدم صيغة خاطئة، نضع قيمة افتراضية أو نرسل خطأ
                messages.error(request, "صيغة الوقت المقدر غير صحيحة. يرجى استخدام HH:MM")
                return render(request, 'company/create_task.html', {'task': task})

        # منع اختيار تاريخ قديم
        if deadline:
            from datetime import date
            try:
                if date.fromisoformat(deadline) < date.today():
                    messages.error(request, "لا يمكن اختيار تاريخ انتهاء قديم.")
                    return render(request, 'company/create_task.html', {'task': task})
            except:
                messages.error(request, "صيغة التاريخ غير صحيحة.")
                return render(request, 'company/create_task.html', {'task': task})

        if task:
            task.title = title
            task.description = description
            task.task_type = task_type
            task.deadline = deadline
            task.difficulty = difficulty
            task.estimated_time = formatted_duration

            if task_file:
                task.task_file = task_file

            task.save()
            messages.success(request, "تم تحديث المهمة بنجاح!")
        else:
            Task.objects.create(
                title=title,
                description=description,
                task_type=task_type,
                deadline=deadline,
                difficulty=difficulty,
                task_file=task_file,
                estimated_time=formatted_duration,
                created_by=request.user,
                status='opened'
            )
            messages.success(request, "تم نشر المهمة بنجاح!")
        
        return redirect('manage_tasks')

    return render(request, 'company/create_task.html', {'task': task})

@login_required
def start_task(request, task_id):
    if request.user.role != 'graduate': return redirect('home')
    
    task = get_object_or_404(Task, id=task_id)
    
    # الحصول على التسليم أو إنشاؤه (لضمان عدم التكرار بسبب unique_together)
    submission, created = Submission.objects.get_or_create(
        user=request.user,
        task=task
    )
    
    # إذا كانت المهمة قد سلمت أو سحبت، نمنعه من الدخول مرة أخرى
    if submission.status in ['submitted', 'withdrawn', 'expired']:
        messages.warning(request, "لا يمكنك بدء هذه المهمة لأنك قمت بتسليمها أو الانسحاب منها مسبقاً.")
        return redirect('task_list')

    # إذا كانت المهمة لم تبدأ بعد، نسجل وقت البداية
    if created or submission.status == 'not_started':
        submission.status = 'in_progress'
        submission.start_time = timezone.now()
        submission.save()
        messages.success(request, "بدأت المهمة، بالتوفيق!")
    
    return redirect('task_session', task_id=task.id)


@login_required
def edit_task_view(request, task_id):
    task = get_object_or_404(Task, id=task_id, created_by=request.user)
    return render(request, 'company/edit_task.html', {'task': task})

@login_required
def archive_task_view(request, task_id):
    task = get_object_or_404(Task, id=task_id, created_by=request.user)
    task.is_archived = True
    task.save()
    messages.success(request, "تم نقل المهمة إلى الأرشيف بنجاح.")
    return redirect('manage_tasks')

@login_required
def delete_task_view(request, task_id):
    task = get_object_or_404(Task, id=task_id, created_by=request.user)
    task.delete()
    messages.success(request, "تم حذف المهمة بنجاح.")
    return redirect('manage_tasks')

@login_required
def candidate_review_view(request):
    # 1. جلب المدخلات
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', 'all')  # جعلنا 'الكل' هو الافتراضي هنا
    task_filter = request.GET.get('task', '')

    # 2. القاعدة الأساسية: جلب كل ما يخص الشركة
    company_tasks = Task.objects.filter(created_by=request.user)
    evaluations = Evaluation.objects.select_related('submission__user', 'submission__task').filter(
        submission__task__created_by=request.user
    )

    # 3. تطبيق فلتر الحالة (فقط إذا لم يكن المختار هو 'الكل')
    if status_filter == 'opened':
        company_tasks = company_tasks.filter(is_deleted=False)
        evaluations = evaluations.filter(submission__task__is_deleted=False)
    elif status_filter == 'closed':
        company_tasks = company_tasks.filter(is_deleted=True)
        evaluations = evaluations.filter(submission__task__is_deleted=True)
    # ملاحظة: إذا كان 'all'، لن يدخل في الشروط أعلاه وسيعرض الجميع

    # 4. فلترة حسب المهمة المحددة من المنسدلة
    if task_filter:
        evaluations = evaluations.filter(submission__task_id=task_filter)

    # 5. فلترة حسب البحث بالاسم
    if search_query:
        evaluations = evaluations.filter(
            Q(submission__user__first_name__icontains=search_query) |
            Q(submission__user__last_name__icontains=search_query)
        )

    # ترتيب النتائج بالأفضل
    evaluations = evaluations.order_by('-technical_score')

    # 6. جلب المقترحات
    ai_suggestions = User.objects.filter(role='graduate').exclude(
        submissions__task__created_by=request.user
    ).distinct()[:3]

    return render(request, 'company/candidate_review.html', {
        'company_tasks': company_tasks,
        'evaluations': evaluations,
        'ai_suggestions': ai_suggestions,
    })

@login_required
def company_profile(request):
    # 'request.user' هو اليوزر (الشركة) اللي مسجل دخول حالياً
    user = request.user
    
    if request.method == 'POST':
        # 1. استقبال البيانات من الفورم (التبويب الأول)
        company_name = request.POST.get('company_name')
        industry = request.POST.get('industry')
        bio = request.POST.get('bio')
        
        # تحديث بيانات اليوزر الأساسية
        user.first_name = company_name
        # إذا كان عندك موديل إضافي للشركة (Profile) يتم تحديث الـ bio والـ industry فيه هنا
        
        # 2. تغيير كلمة المرور (التبويب الثاني)
        old_pass = request.POST.get('old_password')
        new_pass = request.POST.get('new_password')
        
        if old_pass and new_pass:
            if user.check_password(old_pass):
                user.set_password(new_pass)
                user.save()
                # تحديث الجلسة لكي لا يخرج المستخدم بعد تغيير الباسورد
                update_session_auth_hash(request, user)
                messages.success(request, "تم تحديث كلمة المرور بنجاح!")
            else:
                messages.error(request, "كلمة المرور القديمة غير صحيحة.")
        
        # حفظ كل التغييرات
        user.save()
        messages.success(request, "تم حفظ بيانات المنشأة بنجاح!")
        return redirect('company_profile')

    # إرسال بيانات اليوزر للهتمل لعرضها في الخانات
    return render(request, 'company/company_profile.html', {
        'user': user
    })


# -----------------------------------------
# 4. وظائف الخريج والصفحات العامة
# -----------------------------------------

@login_required
def task_list_view(request):
    # 1. التأكد من صلاحية المستخدم
    if request.user.role != 'graduate':
        return redirect('home')
    
    profile, created = GraduateProfile.objects.get_or_create(user=request.user)
    
    if not profile.is_complete():
        messages.warning(request, "يجب إكمال ملفك الشخصي أولاً للوصول للمهام!")
        return redirect('graduate_profile')

    # 2. جلب معرفات المهام المكتملة أو المنسحب منها لاستبعادها
    completed_task_ids = Submission.objects.filter(
        user=request.user,
        status__in=['submitted', 'withdrawn', 'expired']
    ).values_list('task_id', flat=True)

    # 3. جلب المهام الأساسية (غير المحذوفة، غير المؤرشفة، والتي لم تنتهِ صلاحيتها)
    all_tasks = Task.objects.filter(
        is_deleted=False, 
        is_archived=False,
        deadline__gte=timezone.now().date()
    ).exclude(
        id__in=completed_task_ids
    ).order_by('-created_at')

    # 4. الحصول على قيم الفلترة والبحث من الرابط
    query = request.GET.get('search', '')
    difficulty = request.GET.get('difficulty', 'all')

    # 5. تطبيق فلترة البحث النصي (إذا وُجد)
    if query:
        all_tasks = all_tasks.filter(
            Q(title__icontains=query) | Q(created_by__first_name__icontains=query)
        )

    # 6. تطبيق فلترة الصعوبة (إذا وُجدت)
    if difficulty and difficulty != 'all':
        all_tasks = all_tasks.filter(difficulty=difficulty)

    # 7. الترقيم (Paginator)
    paginator = Paginator(all_tasks, 6) 
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'graduate/task_list.html', {
        'page_obj': page_obj, 
        'query': query,
        'current_diff': difficulty
    })


@login_required
def task_session_view(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    submission = get_object_or_404(Submission, user=request.user, task=task)

    if request.method == 'POST':
        action = request.POST.get('action') 
        
        # 1. استقبال البيانات وتجهيزها (دون حفظ)
        submission.text_answer = request.POST.get('answer_text')
        new_file = request.FILES.get('submission_file')
        if new_file:
            submission.file_submission = new_file

        try:
            current_session_seconds = int(request.POST.get('time_spent', 0))
            submission.time_spent += current_session_seconds
        except: 
            pass

        # 2. التحقق من صحة البيانات (القيود التي وضعناها في الـ Model)
        try:
            # هذا السطر سيفحص حجم وصيغة الملف المرفوع
            submission.full_clean() 
        except ValidationError as e:
            # تحويل أخطاء الـ Model إلى رسائل تظهر للمستخدم
            for field, errors in e.message_dict.items():
                for error in errors:
                    messages.error(request, error)
            return render(request, 'graduate/task_session.html', {'task': task, 'submission': submission})


        # 3. معالجة الحفظ بناءً على نوع الزر
        if action == 'save_and_exit':
            submission.status = 'draft'
            submission.is_draft = True
            submission.draft_saves_count += 1
            submission.save()
            messages.success(request, "تم حفظ عملك كمسودة، يمكنك العودة في أي وقت.")
            return redirect('task_list') 

        # التسليم النهائي
        elif action == 'submit_final':
            # التأكد من وجود ملف أو نص عند التسليم النهائي
            if not submission.text_answer and not submission.file_submission:
                messages.error(request, "لا يمكنك تسليم مهمة فارغة!")
                return render(request, 'graduate/task_session.html', {'task': task, 'submission': submission})

            submission.submitted_at = timezone.now()
            submission.status = 'submitted'
            submission.is_draft = False
            submission.save()

            #  حساب المقاييس السلوكية
            try:
                submission.calculate_behavioral_metrics()
            except Exception as e:
                print(f"Error in behavioral metrics: {e}")

            
            task_thread = threading.Thread(
                target=evaluate_submission_with_gemini, 
                args=(submission.id,)
            )
            task_thread.start()
          

            messages.success(request, "تم تسليم المهمة بنجاح، فخورون بجهدك!")
            return redirect('loading_page', submission_id=submission.id)

    return render(request, 'graduate/task_session.html', {'task': task, 'submission': submission})

# الانسحاب
@login_required
def withdraw_task(request, task_id):
    submission = get_object_or_404(Submission, user=request.user, task_id=task_id)
    
    if request.method == 'POST':
        submission.status = 'withdrawn'
        reason = request.POST.get('reason')
        submission.withdrawal_reason = reason if reason else "لم يتم ذكر سبب محدد"
        submission.submitted_at = timezone.now()
        submission.save()

        #  حساب المقاييس السلوكية عند الانسحاب
        submission.calculate_behavioral_metrics()

        # 3. (اختياري) إذا أردتِ تطبيق خصمك الإضافي الخاص (مثلاً 25 نقطة للانسحاب المتأخر)
        # يمكنك تعديل الـ withdrawal_score يدوياً هنا بعد حسبة روان
        evaluation = submission.evaluation
        # هنا دمجنا عملك: لو روان أعطت درجة منخفضة، نؤكد ذلك بخصم إضافي لو كان الوقت متأخراً
        if evaluation.withdrawal_score <= 5: 
             process_withdrawal_logic(submission, 'late')

        messages.info(request, "تم تسجيل انسحابك من المهمة بنجاح.")
        
    return redirect('task_list')


@login_required
def graduate_dashboard_view(request):
    if request.user.role != 'graduate':
        return redirect('home')

    submissions = Submission.objects.filter(user=request.user).select_related('task', 'evaluation').order_by('-created_at')
    
    # حساب أيام الخبرة
    total_hours = submissions.filter(status='submitted').aggregate(Sum('time_spent'))['time_spent__sum'] or 0
    experience_days = total_hours / 3600 / 4 # تحويل من ثواني لساعات ثم لأيام عمل (4 ساعات)

    # حساب المتوسطات للرادار (هنا الربط مع دوال روان)
    avg_stats = Evaluation.objects.filter(submission__user=request.user).aggregate(
        avg_adh=Avg('adherence_score'),
        avg_spd=Avg('completion_speed_ratio'),
        avg_per=Avg('persistence_index'),
        avg_tech=Avg('score')
    )

    overall_endorsement = get_ai_overall_endorsement(request.user)

    # تجهيز بيانات الرادار (بحد أقصى 10 لكل مقياس)
    radar_data = [
        float(avg_stats['avg_adh'] or 0),
        float(avg_stats['avg_spd'] or 0),
        min(float(avg_stats['avg_per'] or 0), 10), # المثابرة قد تزيد عن 10، لذا نحدها
        float((avg_stats['avg_tech'] or 0) / 10)   # تحويل النسبة المئوية لمقياس من 10
    ]

    context = {
        'completed_tasks': submissions.filter(status='submitted'),
        'draft_tasks': submissions.filter(status='draft'),
        'withdrawn_tasks': submissions.filter(status='withdrawn'),
        'progress_percent': min(int((experience_days / 30) * 100), 100),
        'experience_days': experience_days,
        'total_completed': submissions.filter(status='submitted').count(),
        'latest_eval': Evaluation.objects.filter(submission__user=request.user).last(),
        'radar_data': json.dumps(radar_data), # نحولها لـ JSON ليفهمها الـ JavaScript
        'overall_endorsement': overall_endorsement,
    }
    return render(request, 'graduate/dashboard.html', context)


# دالة لمعالجة "معدل الانضباط" عند اتخاذ قرار الانسحاب
def process_withdrawal_logic(submission, stage):
    """
    تُستدعى هذه الدالة عند قيام الطالب بالانسحاب لتحديد الخصم من مؤشر الاحترافية.
    stage: 'early', 'mid', 'late'
    """
    penalties = {
        'early': 2,   # انسحاب مبكر (خسارة بسيطة)
        'mid': 10,    # انسحاب منتصف الطريق (خسارة متوسطة)
        'late': 25    # انسحاب متأخر (خسارة كبيرة)
    }
    
    penalty = penalties.get(stage, 5)
    
    # تحديث مؤشر الاحترافية في التقييم المرتبط بالانسحاب
    if hasattr(submission, 'evaluation'):
        submission.evaluation.withdrawal_score -= penalty
        submission.evaluation.save()

# --- الدوال لصفحة الانتظار ---
@login_required
def loading_page_view(request, submission_id):
    submission = get_object_or_404(Submission, id=submission_id, user=request.user)
    return render(request, 'graduate/loading.html', {'submission': submission})

@login_required
def check_analysis_status(request, submission_id):
    is_ready = Evaluation.objects.filter(submission_id=submission_id).exists()
    return JsonResponse({'is_ready': is_ready})

@login_required
def task_result_view(request, submission_id):
    submission = get_object_or_404(Submission, id=submission_id, user=request.user)
    evaluation = get_object_or_404(Evaluation, submission=submission)
    return render(request, 'graduate/assessment_results.html', {
        'submission': submission,
        'evaluation': evaluation
    })

#هل التقييم موجود في قاعدة البيانات أم لا؟
@login_required
def check_evaluation_status(request, submission_id):
    evaluation = Evaluation.objects.filter(submission_id=submission_id).first()
    is_ready = False
    if evaluation and evaluation.score > 0 and evaluation.strengths:
        is_ready = True

    return JsonResponse({'ready': is_ready})

# -----------------------------------------
# Gemini
# -----------------------------------------
class GeminiBusyError(Exception):
    pass

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type(GeminiBusyError), # يحاول فقط إذا كان السيرفر مشغولاً
    reraise=True # إذا فشل بعد 3 محاولات، يرمي الخطأ الأخير
)

def evaluate_submission_with_gemini(submission_id):
    try:
        submission = Submission.objects.select_related('task').get(id=submission_id)
        task_type = submission.task.task_type
        API_KEY = os.getenv('GEMINI_API_KEY') 
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"
        
        if not API_KEY:
            print("❌ خطأ: لم يتم العثور على مفتاح API في ملف .env")
            return None
        
        # --- التعديل هنا: جلب المحتوى من النص ومن الملف ---
        text_content = submission.text_answer or ""
        file_content = submission.get_file_content() # استدعاء الدالة التي كتبتها في الـ Model
        
        # دمج المحتوى ليكون جاهزاً للـ AI
        # نضع فواصل واضحة ليفهم الـ AI الفرق بين النص المكتوب والكود المرفوع
        full_student_answer = f"""
        النص المكتوب من قبل الطالب:
        {text_content}
        
        محتوى الملف المرفق (إن وجد):
        {file_content}
        """
        # -----------------------------------------------

        # تحديد البرومبت بناءً على النوع
        if task_type == 'code':
            role = "مبرمج"
            criteria = "صحة المنطق، كفاءة الكود، ونظافة التنسيق."
        elif task_type == 'design':
            role = "مصمم UI/UX خبير"
            criteria = "تجربة المستخدم، تناسق الألوان، والإبداع."
        elif task_type == 'text':
            role = "محرر محتوى محترف"
            criteria = "قوة الأسلوب، القواعد اللغوية، ووضوح الرسالة."
        else:
            # احتياطياً في حال وجد نوع غير معروف
            role = "خبير تقني"
            criteria = "الدقة والمهنية في التنفيذ."

        # 2. تجهيز البرومبت بناءً على بيانات الطالب الحقيقية
        prompt = f"""
        بصفتك {role}، قيم إجابة الطالب التالية للمهمة '{submission.task.title}':
        إجابة الطالب: {full_student_answer}
        
        معايير التقييم الأساسية: {criteria}
        
        أعطني النتيجة بصيغة JSON حصراً تحتوي على:
        score (رقم من 100), feedback, strengths (قائمة), improvements (قائمة).
        """

        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }
        headers = {'Content-Type': 'application/json'}

        # 3. الاتصال بـ Gemini
        response = requests.post(url, headers=headers, data=json.dumps(payload), timeout=30)
        print(response.text)

        if response.status_code == 200:
            raw_text = response.json()['candidates'][0]['content']['parts'][0]['text']
            
            
            json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            
                # تحويل القوائم إلى نصوص مفصولة بفاصلة
                strengths_str = ", ".join(result.get('strengths', []))
                improvements_str = ", ".join(result.get('improvements', []))
                ai_score = int(result.get('score', 0))

                evaluation, created = Evaluation.objects.update_or_create(
                    submission=submission,
                    defaults={
                        'score': int(result.get('score', 0)),
                        'technical_score': ai_score,
                        'feedback_summary': result.get('feedback', ''),
                        'strengths': strengths_str,
                        'improvements': improvements_str,
                        'ai_raw_response': raw_text
                    }
                )
                return evaluation
            else:
                print ("لم يتم العثور على JSON في رد الذكاء الاصطناعي")

        elif response.status_code == 503:
            # خيار 1: إرجاع رسالة تنبيه للمستخدم لإعادة المحاولة
            print("Gemini is busy (503). Retrying might help.")
            raise GeminiBusyError("Gemini is overloaded")
        else:
            print(f"Error {response.status_code}: {response.text}")
            return None

    except Exception as e:
        print(f"Error in evaluation: {e}")
        return None
    
    finally:
        print(f"--- انتهت محاولة تقييم المهمة {submission_id} ---")


def get_ai_overall_endorsement(user):
    stats = Evaluation.objects.filter(submission__user=user).aggregate(
        avg_score=Avg('score'),
        avg_adh=Avg('adherence_score'),
        avg_spd=Avg('completion_speed_ratio'),
        total_tasks=Count('id')
    )

    if not stats['total_tasks'] or stats['total_tasks'] == 0:
        return "ابدأ مهامك الأولى لنقوم بتحليل مهارتك وصياغة تزكية مهنية لك."

    # تجهيز البرومبت بناءً على معايير "لوحة التحليلات الجوهرية" 
    prompt = f"""
    بناءً على أداء الخريج في {stats['total_tasks']} مهام:
    - متوسط الدرجة التقنية: {stats['avg_score']}%
    - مؤشر الالتزام بالمواعيد: {stats['avg_adh']}/10
    - مؤشر السرعة: {stats['avg_spd']}/10
    
    اكتب تزكية مهنية قصيرة وجذابة (AI Endorsement) تصف شخصيته المهنية بناءً على هذه البيانات.
    اجعل النص ملهماً وموجزاً جداً بصيغة الغائب.
    """

    try:
        # استدعاء Gemini (تأكدي من استخدام نفس منطق الاستدعاء السابق لديك)
        API_KEY = os.getenv('GEMINI_API_KEY')
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        headers = {'Content-Type': 'application/json'}
        
        response = requests.post(url, headers=headers, data=json.dumps(payload))
        
        if response.status_code == 200:
            res_json = response.json()
            # هنا نقوم بتعريف ai_text الذي كان يسبب الخطأ
            ai_text = res_json['candidates'][0]['content']['parts'][0]['text'].strip()
            return ai_text
        else:
            return "يظهر هذا الخريج التزاماً عالياً وجودة تقنية متميزة في تنفيذ المهام." # رد احتياطي في حال فشل الـ API
            
    except Exception as e:
        print(f"Error: {e}")
        return "خبير واعد يمتلك مهارات تحليلية وتقنية متوازنة." # رد احتياطي عند حدوث خطأ


@login_required
def retry_evaluation_view(request, submission_id):
    # جلب التسليم الخاص بالمستخدم الحالي
    submission = get_object_or_404(Submission, id=submission_id, user=request.user)
    
    # حذف التقييم القديم (إن وجد) للسماح بإعادة التقييم
    Evaluation.objects.filter(submission=submission).delete()
    
    # تشغيل التقييم في الخلفية لكي لا تتعطل الصفحة
    thread = threading.Thread(target=evaluate_submission_with_gemini, args=(submission.id,))
    thread.start()
    
    # رسالة تنبيه للمستخدم
    messages.info(request, "بدأت عملية إعادة التقييم، يرجى الانتظار قليلاً.")
    
    # العودة لصفحة النتائج التي ستقوم الآن بالـ Polling (التحقق المستمر)
    return redirect('task_result', submission_id=submission.id)


def landing_page(request):
    return render(request, 'LandingPage.html')

def account_selection(request):
    return render(request, 'account_selection.html')

@login_required
def graduate_profile(request):
    # 1. جلب البروفايل أو إنشاؤه إذا كان المستخدم يدخل لأول مرة
    profile, created = GraduateProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # 2. استقبال البيانات من الفورم (POST)
        new_name = request.POST.get('full_name')
        profile.full_name = new_name
        user = request.user
        user.full_name = new_name 
        user.save()

        profile.bio = request.POST.get('bio')
        profile.location = request.POST.get('location')
        profile.linkedin_url = request.POST.get('linkedin')
        profile.github_url = request.POST.get('github')
        
        # استقبال خيارات الدوام (JSON)
        profile.work_preference = request.POST.get('work_type')
        profile.job_type_preference = request.POST.get('job_type')
        profile.save()
        # 3. معالجة المهارات (Skills) 
        # ملاحظة: إذا كنتِ تستخدمين نظام الوسوم بالـ JavaScript، سنستقبل المهارات كقائمة
        skill_names = request.POST.getlist('skills[]') 
        if skill_names:
            # مسح المهارات القديمة وإضافة الجديدة (أو تحديثها)
            profile.skills.clear()
            for name in skill_names:
                skill_obj, _ = Skill.objects.get_or_create(name=name)
                profile.skills.add(skill_obj)

        interest_names = request.POST.getlist('interests[]')
        if interest_names:
            profile.career_interests.clear()
            for name in interest_names:
                int_obj, _ = Interest.objects.get_or_create(name=name)
                profile.career_interests.add(int_obj)



        universities = request.POST.getlist('university[]')
        specializations = request.POST.getlist('specialization[]')
        years = request.POST.getlist('grad_year[]')

        # نحذف القديم عشان ما تتكرر البيانات كل ما ضغط "حفظ"
        profile.education.all().delete()
        for i in range(len(universities)):
                if universities[i].strip(): # نتحقق إن الحقل مو فاضي
                    Education.objects.create(
                        profile=profile,
                        university=universities[i],
                        specialization=specializations[i],
                        graduation_year=years[i] if years[i] else 2024 # قيمة افتراضية لو فضى
                    )

        p_titles = request.POST.getlist('project_title[]')
        p_descs = request.POST.getlist('project_desc[]')
        p_links = request.POST.getlist('project_link[]')

        profile.external_projects.all().delete()

        for i in range(len(p_titles)):
            if p_titles[i].strip():
                ExternalProject.objects.create(
                    profile=profile,
                    title=p_titles[i],
                    description=p_descs[i],
                    link=p_links[i]
                )

        messages.success(request, "تم تحديث ملفك الشخصي بنجاح!")
        return redirect('graduate_profile')
    
    # 4. تجهيز البيانات للعرض في التمبلت
    context = {
        'profile': profile,
        'all_skills': Skill.objects.all(), 
        'all_interests': Interest.objects.all(),
        'education': profile.education.all(),
        'projects': profile.external_projects.all(),
    }
    
    return render(request, 'graduate/graduate_profile.html', context)
# -----------------------------------------
# 5. REST API
# -----------------------------------------

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer

class SubmissionViewSet(viewsets.ModelViewSet):
    queryset = Submission.objects.all()
    serializer_class = SubmissionSerializer

