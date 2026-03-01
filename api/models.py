from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from django.utils import timezone

# 1. جدول المستخدمين المخصص
class User(AbstractUser):
    ROLE_CHOICES = [
        ('graduate', 'Graduate'),
        ('company', 'Company'),
        ('admin', 'Admin'),
    ]
    
    company_name = models.CharField(max_length=150, null=True, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='graduate')

    def __str__(self):
        return self.username

# 2. جدول المهام
class Task(models.Model):
    STATUS_CHOICES = [
        ('opened', 'Opened'),
        ('closed', 'Closed'),
    ]
    
    title = models.CharField(max_length=150)
    description = models.TextField(null=True, blank=True)
    task_type = models.CharField(max_length=50, null=True, blank=True)
    deadline = models.DateField(null=True, blank=True) 
    time_limit = models.IntegerField(null=True, blank=True, help_text="المدة بالدقائق") 
    task_file = models.FileField(upload_to='tasks_files/', null=True, blank=True)

    # الحقل الجديد: مستوى الصعوبة
    DIFFICULTY_CHOICES = [
        ('easy', 'سهل'),
        ('medium', 'متوسط'),
        ('hard', 'صعب'),
    ]
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES)
        
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tasks')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='opened')
    is_deleted = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    # عدد المتقدمين للمهمة
    @property
    def applicants_count(self):
        return self.submissions.count()

    # حالة المهمة حسب الوقت
    @property
    def real_time_status(self):
        if not self.deadline:
            return "No Deadline"
        today = timezone.now().date()
        if today <= self.deadline:
            return "Active"
        return "Closed"
    
    @property
    # حساب "الأيام المتبقية"
    def days_left(self):
        today = timezone.now().date() 
        
        if self.deadline:
            delta = self.deadline - today
            days = delta.days
            return days if days > 0 else 0
        return 0

# 3. جدول التسليمات
class Submission(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='submissions')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='submissions')
    text_answer = models.TextField(null=True, blank=True)
    file_submission = models.FileField(upload_to='submissions/', null=True, blank=True) 
    time_spent = models.IntegerField(default=0, help_text="الوقت بالثواني")
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'task')

    def __str__(self):
        return f"{self.user.username} - {self.task.title}"

# 4. جدول التقييمات
class Evaluation(models.Model):
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='evaluation')
    technical_score = models.IntegerField(default=0)
    soft_score = models.IntegerField(default=0)
    confidence = models.IntegerField(default=0)
    feedback = models.TextField(null=True, blank=True)
    evaluated_at = models.DateTimeField(auto_now_add=True)

# 5. جدول معرض الأعمال
class PortfolioEntry(models.Model):
    VISIBILITY_CHOICES = [
        ('public', 'Public'),
        ('private', 'Private'),
    ]
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='portfolio_entry')
    summary = models.TextField(null=True, blank=True)
    visibility = models.CharField(max_length=10, choices=VISIBILITY_CHOICES, default='public')
    created_at = models.DateTimeField(auto_now_add=True)
