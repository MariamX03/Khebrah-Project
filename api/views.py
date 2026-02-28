from rest_framework import viewsets
from .models import User, Task, Submission
from .serializers import UserSerializer, TaskSerializer, SubmissionSerializer
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages

# -----------------------------------------
# الصفحة الرئيسية
# -----------------------------------------
@login_required
def home_view(request):
    print(f"Logged in user: {request.user.email}, Role: {request.user.role}")

    if request.user.is_superuser or request.user.role == 'admin':
        return redirect('/admin/')
    elif request.user.role == 'company':
        return render(request, 'company/dashboard.html')
    elif request.user.role == 'graduate':
        return render(request, 'graduate/task_list.html')

    return redirect('landing_page')

# -----------------------------------------
# تسجيل الدخول
# -----------------------------------------
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        user = authenticate(request, username=email, password=password)

        if user:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, "خطأ في الإيميل أو كلمة المرور")
            return render(request, 'login.html', {"error": True})

    return render(request, 'login.html', {})

# -----------------------------------------
# تسجيل الخروج
# -----------------------------------------
def logout_view(request):
    logout(request)
    return redirect('landing_page')

# -----------------------------------------
# صفحات ثابتة
# -----------------------------------------
def landing_page(request):
    return render(request, 'LandingPage.html')

def account_selection(request):
    return render(request, 'account_selection.html')

# -----------------------------------------
# تسجيل الخريج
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
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role='graduate'
            )
            messages.success(request, "تم إنشاء حسابك بنجاح!")
            return redirect('login')
        except Exception as e:
            messages.error(request, f"حدث خطأ: {e}")

    return render(request, 'graduate_register.html')

# -----------------------------------------
# تسجيل الشركة
# -----------------------------------------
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
                username=email,
                email=email,
                password=password,
                first_name=company_name,
                role='company'
            )
            messages.success(request, "تم تسجيل شركتكم بنجاح!")
            return redirect('login')
        except Exception as e:
            messages.error(request, f"حدث خطأ: {e}")

    return render(request, 'company_register.html')

# -----------------------------------------
# إدارة المهام
# -----------------------------------------
@login_required
def manage_tasks_view(request):
    tasks = Task.objects.filter(created_by=request.user, is_archived=False)
    archived_tasks = Task.objects.filter(created_by=request.user, is_archived=True)

    return render(request, 'company/manage_tasks.html', {
        'tasks': tasks,
        'archived_tasks': archived_tasks
    })

# -----------------------------------------
# إنشاء مهمة
# -----------------------------------------
@login_required
def create_task_view(request):
    return render(request, 'company/create_task.html')

@login_required
def save_task_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        deadline = request.POST.get('deadline')
        file = request.FILES.get('file')

        Task.objects.create(
            title=title,
            description=description,
            deadline=deadline if deadline else None,
            task_file=file,
            created_by=request.user
        )

        return redirect('manage_tasks')

    return redirect('create_task')

# -----------------------------------------
# تعديل مهمة
# -----------------------------------------
@login_required
def edit_task_view(request, task_id):
    task = get_object_or_404(Task, id=task_id, created_by=request.user)

    if request.method == 'POST':
        task.title = request.POST.get('title')
        task.description = request.POST.get('description')
        task.deadline = request.POST.get('deadline') or None

        if request.FILES.get('file'):
            task.task_file = request.FILES.get('file')

        task.save()
        return redirect('manage_tasks')

    return render(request, 'company/edit_task.html', {'task': task})

# -----------------------------------------
# حذف مهمة
# -----------------------------------------
@login_required
def delete_task_view(request, task_id):
    task = get_object_or_404(Task, id=task_id, created_by=request.user)
    task.delete()
    return redirect('manage_tasks')

# -----------------------------------------
# أرشفة مهمة
# -----------------------------------------
@login_required
def archive_task_view(request, task_id):
    task = get_object_or_404(Task, id=task_id, created_by=request.user)
    task.is_archived = True
    task.save()
    return redirect('manage_tasks')
