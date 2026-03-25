from rest_framework import viewsets
from .models import User, Task, Submission, Evaluation
from .serializers import UserSerializer, TaskSerializer, SubmissionSerializer
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Q
from datetime import timedelta
import json
from django.conf import settings

# نختار بينهن
import openai
import google.generativeai as genai

# -----------------------------------------
# 1. نظام الهوية والتوجيه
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
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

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
    if request.user.role != 'company': return redirect('home')
    active_tasks_count = Task.objects.filter(created_by=request.user, status='opened').count()
    return render(request, 'company/dashboard.html', {'active_tasks_count': active_tasks_count})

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
def save_task_view(request):
    if request.method == 'POST':
        try:
            Task.objects.create(
                title=request.POST.get('title'),
                description=request.POST.get('description'),
                task_type=request.POST.get('task_type'),
                deadline=request.POST.get('deadline') or None,
                task_file=request.FILES.get('task_file'),
                created_by=request.user,
                status='opened'
            )
            messages.success(request, "تم نشر المهمة بنجاح!")
            return redirect('manage_tasks') 
        except Exception as e:
            messages.error(request, f"حدث خطأ أثناء الحفظ: {e}")
            return redirect('create_task')
            
    return redirect('create_task')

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

@login_required
def task_session_view(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    submission = get_object_or_404(Submission, user=request.user, task=task)

    if request.method == 'POST':
        submission.text_answer = request.POST.get('answer_text')
        submission.file_submission = request.FILES.get('submission_file')
        submission.submitted_at = timezone.now() # تسجيل وقت التسليم الفعلي
        submission.status = 'submitted' # تحويل الحالة
        
        # حساب الوقت المستغرق برمجياً بدلاً من الاعتماد الكلي على العداد
        submission.calculate_duration() 
        submission.save()
        
        messages.success(request, "تم تسليم المهمة بنجاح، سيتم تقييمك قريباً.")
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
# نختار بينهم
# -----------------------------------------

# 1. openai
def evaluate_submission_with_ai(submission_id):
    submission = Submission.objects.get(id=submission_id)
    task = submission.task
    
    # إعداد الطلب للذكاء الاصطناعي (Prompt)
    prompt = f"""
    أنت مقيم تقني خبير في منصة 'خبرة'. قم بتقييم إجابة الخريج بناءً على المهمة التالية:
    عنوان المهمة: {task.title}
    وصف المهمة: {task.description}
    
    إجابة الخريج:
    {submission.answer_text}
    
    المطلوب منك هو الرد بصيغة JSON فقط تحتوي على الحقول التالية باللغة العربية:
    1. score: درجة من 100.
    2. feedback_summary: رسالة تحفيزية قصيرة.
    3. strengths: أهم 3 نقاط قوة مفصولة بفاصلة.
    4. improvements: أهم نقطتي تطوير مفصولة بفاصلة.
    5. technical_details: تحليل تقني عميق للإجابة.
    """

    try:
        client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4o", # أو gpt-3.5-turbo
            messages=[{"role": "user", "content": prompt}],
            response_format={ "type": "json_object" }
        )
        
        # تحويل رد AI إلى بيانات JSON
        result = json.loads(response.choices[0].message.content)
        
        # حفظ التقييم في قاعدة البيانات
        evaluation, created = Evaluation.objects.update_or_create(
            submission=submission,
            defaults={
                'score': result.get('score', 0),
                'feedback_summary': result.get('feedback_summary', ''),
                'strengths': result.get('strengths', ''),
                'improvements': result.get('improvements', ''),
                'ai_raw_response': response.choices[0].message.content
            }
        )
        return evaluation

    except Exception as e:
        print(f"Error in AI Evaluation: {e}")
        return None

# 2.Gemini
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
    return render(request, 'profile.html')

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
