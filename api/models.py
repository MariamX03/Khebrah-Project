from django.db import models

# 1. جدول المستخدمين
class User(models.Model):
    ROLE_CHOICES = [
        ('graduate', 'Graduate'),
        ('company', 'Company'),
        ('admin', 'Admin'),
    ]
    
    first_name = models.CharField(max_length=100, null=True, blank=True)
    last_name = models.CharField(max_length=100, null=True, blank=True)
    company_name = models.CharField(max_length=150, null=True, blank=True)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255) # في Django الحقيقي نستخدم نظام الحماية المدمج، لكن سنلتزم بتصميمك حالياً
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email

# 2. جدول المهام
class Task(models.Model):
    STATUS_CHOICES = [
        ('opened', 'Opened'),
        ('closed', 'Closed'),
    ]
    
    title = models.CharField(max_length=150)
    description = models.TextField(null=True, blank=True)
    task_type = models.CharField(max_length=50, null=True, blank=True)
    time_limit = models.IntegerField(null=True, blank=True) # بالدقائق مثلاً
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='opened')
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

# 3. جدول التسليمات (Submissions)
class Submission(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='submissions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submissions')
    text_answer = models.TextField(null=True, blank=True)
    file_path = models.CharField(max_length=255, null=True, blank=True) # أو FileField لاحقاً
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # منع المستخدم من تسليم نفس المهمة مرتين (Unique Key)
        unique_together = ('user', 'task')

# 4. جدول التقييمات
class Evaluation(models.Model):
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='evaluation')
    technical_score = models.IntegerField(default=0)
    soft_score = models.IntegerField(default=0)
    confidence = models.IntegerField(default=0)
    feedback = models.TextField(null=True, blank=True)
    evaluated_at = models.DateTimeField(auto_now_add=True)

# 5. جدول معرض الأعمال (Portfolio)
class PortfolioEntry(models.Model):
    VISIBILITY_CHOICES = [
        ('public', 'Public'),
        ('private', 'Private'),
    ]
    
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='portfolio_entry')
    summary = models.TextField(null=True, blank=True)
    visibility = models.CharField(max_length=10, choices=VISIBILITY_CHOICES, default='public')
    created_at = models.DateTimeField(auto_now_add=True)