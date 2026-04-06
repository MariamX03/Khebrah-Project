import json
import google.generativeai as genai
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
import google.generativeai as genai
from django.db.models import Q, Avg
from django.http import HttpResponse
from django.conf import settings

from rest_framework import viewsets, request
from .models import User, Task, Submission, Evaluation
from .serializers import UserSerializer, TaskSerializer, SubmissionSerializer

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
        from django.db.models import Q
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


# @login_required
# def task_session_view(request, task_id):
#     task = get_object_or_404(Task, id=task_id)
#     submission = get_object_or_404(Submission, user=request.user, task=task)

#     if request.method == 'POST':
#         action = request.POST.get('action') 
        
#         # تحديث البيانات المشتركة (النص، الملف، والوقت التراكمي)
#         submission.text_answer = request.POST.get('answer_text')
#         if request.FILES.get('submission_file'):
#             submission.file_submission = request.FILES.get('submission_file')

#         try:
#             current_session_seconds = int(request.POST.get('time_spent', 0))
#             submission.time_spent += current_session_seconds
#         except: pass

#         # الحالة الأولى: حفظ وإغلاق (المسودة)
#         if action == 'save_and_exit':
#             submission.status = 'draft'
#             submission.is_draft = True
#             submission.draft_saves_count += 1
#             submission.save()
#             messages.success(request, "تم حفظ عملك كمسودة، يمكنك العودة في أي وقت.")
#             return redirect('task_list') # الخروج للقائمة

#         # الحالة الثانية: التسليم النهائي
#         elif action == 'submit_final':
#             # (اختياري) التحقق من حجم الملف هنا
#             submission.submitted_at = timezone.now()
#             submission.status = 'submitted'
#             submission.is_draft = False
#             submission.save()
#             messages.success(request, "تم تسليم المهمة بنجاح، فخورون بجهدك!")
#             return redirect('task_list')

#     return render(request, 'graduate/task_session.html', {'task': task, 'submission': submission})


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
        except: pass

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
            messages.success(request, "تم حفظ المسودة بنجاح.")
            return redirect('task_list')

        elif action == 'submit_final':
            # التأكد من وجود ملف أو نص عند التسليم النهائي
            if not submission.text_answer and not submission.file_submission:
                messages.error(request, "لا يمكنك تسليم مهمة فارغة!")
                return render(request, 'graduate/task_session.html', {'task': task, 'submission': submission})

            submission.submitted_at = timezone.now()
            submission.status = 'submitted'
            submission.is_draft = False
            submission.save()
            
            # استدعاء تقييم الذكاء الاصطناعي (Gemini) تلقائياً بعد الحفظ
            # evaluate_submission_with_gemini(submission.id) 

            messages.success(request, "تم تسليم المهمة بنجاح، فخورون بجهدك!")
            return redirect('task_list')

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
        messages.info(request, "تم تسجيل انسحابك من المهمة بنجاح.")
        
    return redirect('task_list')

# -----------------------------------------
# Gemini
# -----------------------------------------

def evaluate_submission_with_gemini(submission_id):
    submission = Submission.objects.get(id=submission_id)
    task = submission.task
    
    # إعداد المفتاح (يفضل وضعه في settings.py لاحقاً)
    #genai.configure(api_key="AIzaSy...")
    
    # اختيار الموديل السريع والمجاني
    model = genai.GenerativeModel('gemini-1.5-flash',
                              generation_config={"response_mime_type": "application/json"})
    
    prompt = f"""
    بصفتك مقيم تقني في منصة 'خبرة'، قيم هذه الإجابة:
    المهمة: {task.title}
    الوصف: {task.description}
    إجابة الخريج: {submission.answer_text}
    الوقت الفعلي المستغرق: {submission.time_spent // 60} دقيقة.
    عدد مرات حفظ المسودة: {submission.draft_saves_count} مرة.

    (ملاحظة للمقيم: كثرة المسودات مع وقت طويل قد تدل على دقة عالية أو تردد، 
    وقلة المسودات مع وقت قصير جداً قد تدل على سرعة أو استعجال).
    
    رد بصيغة JSON فقط بالعربية:
    {{
      "score": "رقم من 100",
      "feedback_summary": "رسالة تحفيزية",
      "strengths": "3 نقاط قوة مفصولة بفاصلة",
      "improvements": "نقطتي تطوير مفصولة بفاصلة"
    }}
    """

    try:
        response = model.generate_content(prompt)
        result = json.loads(response.text)
        
        # حفظ النتائج في قاعدة البيانات
        evaluation, created = Evaluation.objects.update_or_create(
            submission=submission,
            defaults={
                'score': int(result.get('score', 0)),
                'feedback_summary': result.get('feedback_summary', ''),
                'strengths': result.get('strengths', ''),
                'improvements': result.get('improvements', ''),
                'ai_raw_response': response.text
            }
        )
        return evaluation
    except Exception as e:
        print(f"Gemini Error: {e}")
        return None


def landing_page(request):
    return render(request, 'LandingPage.html')

def account_selection(request):
    return render(request, 'account_selection.html')

@login_required
def profile_view(request):
    return render(request, 'company/company_profile.html')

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
