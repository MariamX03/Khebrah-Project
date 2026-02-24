from rest_framework import viewsets
from .models import User, Task, Submission
from .serializers import UserSerializer, TaskSerializer, SubmissionSerializer
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages 
from django.shortcuts import get_object_or_404

# 1. الصفحة الرئيسية (تحويل المستخدم بناءً على دوره)
@login_required
def home_view(request):
# طباعة الدور في الـ Terminal تساعدك جداً في التتبع (Debugging)
    print(f"Logged in user: {request.user.email}, Role: {request.user.role}")

    if request.user.is_superuser or request.user.role == 'admin':
        return redirect('/admin/') # توجيه الآدمن للوحة التحكم الرسمية
        
    elif request.user.role == 'company':
        return render(request, 'company/dashboard.html')
        
    elif request.user.role == 'graduate':
        return render(request, 'graduate/task_list.html')
    
    # في حال وجود مستخدم بدون دور واضح (حماية إضافية)
    return redirect('landing_page')

# 2. صفحة تسجيل الدخول (عرض + معالجة البيانات)
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home') # إذا كان مسجل دخول أصلاً يروح للرئيسية

    if request.method == 'POST':
        email = request.POST.get('email') # افترضنا تسجيل الدخول بالإيميل
        password = request.POST.get('password')
        
        # ديجانجو يحتاج username للتحقق، إذا استخدمتِ الإيميل كـ username
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            login(request, user) # هنا تبدأ الـ Session وتخزن في الـ Cookie
            return redirect('home')
        else:
            messages.error(request, "خطأ في الإيميل أو كلمة المرور")
            
    return render(request, 'login.html')

# 3. تسجيل الخروج
def logout_view(request):
    logout(request) # حذف الجلسة (Session)
    return redirect('landing_page')

# --- صفحات العرض الثابتة ---
def landing_page(request):
    return render(request, 'LandingPage.html')

def account_selection(request):
    return render(request, 'account_selection.html')

# --- صفحات التسجيل  ---
def graduate_register(request):
    if request.method == 'POST':
        # 1. سحب البيانات بنفس الأسماء الموجودة في الـ HTML
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        # 2. التحقق من تطابق كلمات المرور
        if password != confirm_password:
            messages.error(request, "كلمات المرور غير متطابقة")
            return render(request, 'graduate_register.html')

        # 3. التحقق من وجود الإيميل مسبقاً
        if User.objects.filter(email=email).exists():
            messages.error(request, "هذا البريد الإلكتروني مسجل مسبقاً")
            return render(request, 'graduate_register.html')

        # 4. إنشاء المستخدم وحفظه
        try:
            user = User.objects.create_user(
                username=email, # نستخدم الإيميل كـ username فريد للنظام
                email=email,
                password=password, # دالة create_user تتكفل بتشفير الباسورد تلقائياً
                first_name=first_name,
                last_name=last_name,
                role='graduate'
            )
            messages.success(request, "تم إنشاء حسابك بنجاح! يمكنك الآن تسجيل الدخول.")
            return redirect('login')
        except Exception as e:
            messages.error(request, f"حدث خطأ أثناء التسجيل: {e}")

    return render(request, 'graduate_register.html')

def company_register(request):
    if request.method == 'POST':
        # 1. استقبال البيانات
        company_name = request.POST.get('company_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        # 2. التحقق من تطابق كلمات المرور
        if password != confirm_password:
            messages.error(request, "كلمات المرور غير متطابقة")
            return render(request, 'company_register.html')

        # 3. التحقق من وجود الإيميل مسبقاً
        if User.objects.filter(email=email).exists():
            messages.error(request, "هذا البريد الإلكتروني مسجل مسبقاً")
            return render(request, 'company_register.html')

        # 4. إنشاء مستخدم الشركة
        try:
            user = User.objects.create_user(
                username=email, 
                email=email,
                password=password,
                first_name=company_name, # نضع اسم الشركة في خانة الاسم الأول مؤقتاً
                role='company' # أهم نقطة للتوجيه الصحيح
            )
            messages.success(request, "تم تسجيل شركتكم بنجاح! يمكنكم الآن تسجيل الدخول.")
            return redirect('login')
        except Exception as e:
            messages.error(request, f"حدث خطأ: {e}")

    return render(request, 'company_register.html')

# --- API ViewSets (للمستقبل أو للربط مع تطبيقات الجوال) ---
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    # حماية الـ API لضمان أن المسجلين فقط من يصلون للبيانات
    # permission_classes = [IsAuthenticated]


    
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer

class SubmissionViewSet(viewsets.ModelViewSet):
    queryset = Submission.objects.all()
    serializer_class = SubmissionSerializer

    # --- روابط الخريج (Graduate) ---

@login_required
def task_list_view(request):
    # جلب المهام النشطة فقط لعرضها للخريج
    # تعديل: إضافة is_archived=False
    tasks = Task.objects.filter(status='opened', is_deleted=False, is_archived=False).order_back('-created_at')
    return render(request, 'graduate/task_list.html', {'tasks': tasks})

@login_required
def task_session_view(request, task_id):
    # جلب مهمة محددة بناءً على الرقم التعريفي
    #task = get_object_or_404(Task, id=task_id)

    task = {
            'id': task_id,
            'title': 'إنشاء قاعدة بيانات (تجريبي)',
            'company': 'شركة الحلول الذكية',
            'description': 'وصف المهمة هنا...',
        }

    return render(request, 'graduate/task_session.html', {'task': task})

# --- روابط الشركة (Company) ---

@login_required
def dashboard_view(request):
    # جلب إحصائيات سريعة للوحة التحكم
    active_tasks_count = Task.objects.filter(created_by=request.user, status='opened').count()
    return render(request, 'company/dashboard.html', {
        'active_tasks_count': active_tasks_count
    })

@login_required
def manage_tasks_view(request):
    # عرض المهام الخاصة بهذه الشركة فقط
    # تعديل: إضافة is_archived=False لعرض المهام النشطة فقط
    tasks = Task.objects.filter(created_by=request.user, is_deleted=False, is_archived=False).order_by('-created_at')
    # يمكنك إضافة استعلام آخر لجلب الأرشيف إذا أردت صفحة منفصلة
    archived_tasks = Task.objects.filter(created_by=request.user, is_archived=True)
    return render(request, 'company/manage_tasks.html', {'tasks': tasks, 'archived_tasks': archived_tasks})

@login_required
def create_task_view(request):
    return render(request, 'company/create_task.html')

@login_required
def save_task_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        task_type = request.POST.get('task_type')
        deadline = request.POST.get('deadline')
        task_file = request.FILES.get('task_file') # للملفات نستخدم FILES وليس POST

        # إنشاء المهمة في قاعدة البيانات
        Task.objects.create(
            title=title,
            description=description,
            task_type=task_type,
            deadline=deadline,
            task_file=task_file,
            created_by=request.user,
            status='opened'
        )
        messages.success(request, "تم نشر المهمة بنجاح!")
        return redirect('manage_tasks')
    
    return redirect('create_task')


@login_required
def archive_task_view(request, task_id):
    # التأكد أن الشركة هي من تملك المهمة قبل أرشفتها
    task = get_object_or_404(Task, id=task_id, created_by=request.user)
    task.is_archived = True
    task.save()
    messages.success(request, "تم نقل المهمة إلى الأرشيف بنجاح.")
    return redirect('manage_tasks')

# --- الملف الشخصي ---

@login_required
def profile_view(request):
    return render(request, 'profile.html')