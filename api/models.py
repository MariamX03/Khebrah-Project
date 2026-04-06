import os
import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import FileExtensionValidator 
from django.core.exceptions import ValidationError


# دالة مخصصة للتحقق من حجم الملف (الحد الأقصى 5 ميجابايت)
def validate_file_size(value):
    filesize = value.size
    if filesize > 5 * 1024 * 1024:  # 5MB
        raise ValidationError("حجم الملف كبير جداً! الحد الأقصى المسموح به هو 5 ميجابايت.")
    
# دالة لتوليد مسار واسم فريد للملف
def get_file_path(instance, filename):
    ext = filename.split('.')[-1] # جلب الامتداد (pdf أو zip)
    filename = f"{uuid.uuid4()}.{ext}" # تغيير الاسم إلى UUID عشوائي
    # تخزين الملف في مجلد يحمل تاريخ اليوم (مثلاً: submissions/2026/04/uuid.pdf)
    return os.path.join('submissions', timezone.now().strftime('%Y/%m/%d'), filename)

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
    deadline = models.DateField(null=True, blank=True) 
    # time_limit = models.IntegerField(null=True, blank=True, help_text="المدة بالدقائق") 
    task_file = models.FileField(upload_to='tasks_files/', null=True, blank=True)
    
    # نوع المهمة
    TASK_TYPE_CHOICES = [
        ('code', 'Programming'),
        ('design', 'Design'),
        ('text', 'Technical Writing'),
    ]
    
    task_type = models.CharField(
        max_length=20,
        choices=TASK_TYPE_CHOICES,
        default='code',
        verbose_name="نوع المهمة"
    )

    DIFFICULTY_CHOICES = [
        ('easy', 'سهل'),
        ('medium', 'متوسط'),
        ('hard', 'صعب'),
    ]
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES)
        
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tasks', limit_choices_to={'role': 'company'})
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='opened')
    is_deleted = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    estimated_time = models.DurationField(
        help_text="الوقت المقدر لإنهاء المهمة (مثلاً: 02:00:00 لساعتين)",
        null=True, 
        blank=True
    )

    def __str__(self):
        return self.title

    # عدد المتقدمين للمهمة
    @property
    def applicants_count(self):
        return self.submissions.count()

    # حالة المهمة 
    @property
    def smart_status(self):
        today = timezone.now().date()
        
        # ترتيب الأولوية: الأرشفة أولاً، ثم الموعد النهائي، ثم الحالة اليدوية
        if self.is_archived:
            return {'label': 'مؤرشفة', 'class': 'archived'}
        
        if self.deadline and self.deadline < today:
            return {'label': 'منتهية', 'class': 'expired'}
        
        if self.status == 'opened':
            return {'label': 'نشطة', 'class': 'active'}
        
        return {'label': 'مغلقة', 'class': 'closed'}
    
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
    STATUS_CHOICES = [
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('draft', 'Draft'),          # حالة المسودة
        ('submitted', 'Submitted'),
        ('expired', 'Expired'),
        ('withdrawn', 'Withdrawn'),
    ]
    
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='submissions')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='submissions')

    # حالة المهمة
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started')
    
    # المسودة
    is_draft = models.BooleanField(default=False, help_text="هل هذا العمل حالياً مسودة؟")
    draft_saves_count = models.PositiveIntegerField(default=0, help_text="عدد مرات الضغط على حفظ كمسودة")

    # تتبع الوقت
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    start_time = models.DateTimeField(null=True, blank=True) # يُسجل عند الضغط على "ابدأ"
    submitted_at = models.DateTimeField(null=True, blank=True) # يُسجل عند الرفع الفعلي فقط
    time_spent = models.IntegerField(default=0, help_text="الوقت الفعلي المستغرق بالثواني")
    

    # مخرجات التسليم
    text_answer = models.TextField(null=True, blank=True)

    # إضافة الـ Validators
    # التعديل هنا في حقل upload_to
    file_submission = models.FileField(
        upload_to=get_file_path, # نمرر الدالة التي أنشأناها هنا
        null=True, 
        blank=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['pdf', 'zip']),
            validate_file_size # الحجم المقترح
        ],
        help_text="المسموح: PDF أو ZIP فقط بحد أقصى 5MB"
    )
    
    # حالات خاصة
    withdrawal_reason = models.TextField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'task')

    def __str__(self):
        return f"{self.user.username} - {self.task.title} ({self.status})"

# 4. جدول التقييمات
class Evaluation(models.Model):
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='evaluation')
    
    # الدرجات (Score)
    score = models.IntegerField(default=0) # الدرجة الكلية التي تظهر في الدائرة
    technical_score = models.IntegerField(default=0)
    soft_score = models.IntegerField(default=0)
    
    # المقاييس السلوكية الجديدة
    adherence_score = models.FloatField(null=True, blank=True)
    withdrawal_score = models.FloatField(null=True, blank=True)
    completion_speed_ratio = models.FloatField(null=True, blank=True)
    persistence_index = models.FloatField(null=True, blank=True)

    # التغذية الراجعة (Feedback) - متوافقة مع الـ Tags في HTML
    feedback_summary = models.TextField(null=True, blank=True) # الرسالة التحفيزية (أداء رائع!)
    strengths = models.TextField(null=True, blank=True) # يتم تخزينها كنص مفصول بفاصلة: "تنظيم، سرعة، دقة"
    improvements = models.TextField(null=True, blank=True) # فرص التطوير: "الأداء، التعليقات"
    
    # بيانات إضافية للـ AI والـ Portfolio
    soft_skills_details = models.JSONField(null=True, blank=True)
    ai_raw_response = models.TextField(null=True, blank=True) # لتخزين رد الـ AI كاملاً للرجوع له عند الخطأ
    
    evaluated_at = models.DateTimeField(auto_now_add=True)

    @property
    def strengths_list(self):
        if self.strengths:
            return [s.strip() for s in self.strengths.split(',')]
        return []

    @property
    def improvements_list(self):
        if self.improvements:
            return [i.strip() for i in self.improvements.split(',')]
        return []

    def __str__(self):
        return f"Evaluation for {self.submission.task.title} - {self.score}%"
    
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
