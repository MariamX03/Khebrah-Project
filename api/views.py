from rest_framework import viewsets
from .models import User, Task, Submission
from .serializers import UserSerializer, TaskSerializer, SubmissionSerializer
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

@login_required
def home_view(request):
    if request.user.role == 'company':
        return render(request, 'dashboard.html')
    return render(request, 'task_list.html')

def landing_page(request):
    return render(request, 'LandingPage.html')

def account_selection(request):
    return render(request, 'account_selection.html')

def graduate_register(request):
    return render(request, 'graduate_register.html')

def company_register(request):
    return render(request, 'company_register.html')

def login_view(request):
    return render(request, 'login.html')

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer

class SubmissionViewSet(viewsets.ModelViewSet):
    queryset = Submission.objects.all()
    serializer_class = SubmissionSerializer