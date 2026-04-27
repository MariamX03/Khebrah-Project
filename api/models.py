import os
import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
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
    full_name = models.CharField(max_length=200, null=True, blank=True, verbose_name="الاسم الكامل")
    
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
    file_submission = models.FileField(
        upload_to=get_file_path, 
        null=True, 
        blank=True,
        validators=[
            FileExtensionValidator(allowed_extensions=[
                'pdf', 'zip', 'c', 'cpp', 'py', 'java', 'sql', 'html', 'css', 'js',
                'jpg', 'jpeg', 'png' 
            ]),
            validate_file_size 
        ],
        help_text="المسموح: ملفات PDF، ملفات مضغوطة ZIP، صور (JPG, JPEG, PNG)، أو ملفات برمجية بحد أقصى 5MB"
    )

    # حالات خاصة
    withdrawal_reason = models.TextField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'task')

    def __str__(self):
        return f"{self.user.username} - {self.task.title} ({self.status})"

    # -----------------------------
    #   دوال حساب المقاييس
    # -----------------------------

    # 1. الالتزام بالمواعيد
    def calc_adherence_score(self):
        if not self.submitted_at or not self.task.deadline:
            return 0
        
        task_deadline = self.task.deadline
        submission_date = self.submitted_at.date()

        delta = self.task.deadline - self.submitted_at.date()

        if delta.days >= 1:
            return 10
        elif delta.days == 0:
            return 7
        else:
            return 0

    # 2. احترافية الانسحاب
    def calc_withdrawal_score(self):
        if self.status == 'withdrawn' and self.start_time:
            total_days = (self.task.deadline - self.start_time.date()).days
            used_days = (timezone.now().date() - self.start_time.date()).days

            if total_days <= 0:
                return 0

            ratio = used_days / total_days

            if ratio <= 0.1:
                return 10
            elif ratio >= 0.9:
                return 2
            else:
                return 5

        if self.status == 'expired':
            return 0

        return None

    # 3. سرعة الإنجاز
    def calc_completion_speed(self):
        if not self.submitted_at or not self.start_time or not self.task.estimated_time:
            return None
        
        actual_duration = self.submitted_at - self.start_time
        estimated_duration = self.task.estimated_time

        try:
            ratio = actual_duration.total_seconds() / estimated_duration.total_seconds()
            
            if 0.7 <= ratio <= 1.1:
                return 10  # التزام ممتاز بالوقت
            elif ratio < 0.5:
                return 6   # سرعة مبالغ فيها قد تشير لعدم الدقة
            else:
                return 4   # تأخير عن الوقت المقدر
        except ZeroDivisionError:
            return 0

    # 4. المثابرة
    def calc_persistence_index(self):
        return self.draft_saves_count
    

    # 5. ميثود لجلب البيانات جاهزة للنافذة المنبثقة
    def get_modal_data(self):
        return {
            'title': self.task.title,
            'type': self.task.get_task_type_display(),
            'answer': self.text_answer or "محتوى مرفق (ملف)",
            'feedback': self.evaluation.feedback_summary if hasattr(self, 'evaluation') else "لا يوجد تحليل بعد",
            'score': self.evaluation.score if hasattr(self, 'evaluation') else 0,
            'strengths': self.evaluation.strengths_list if hasattr(self, 'evaluation') else [],
            'improvements': self.evaluation.improvements_list if hasattr(self, 'evaluation') else [],
        }

    
    def get_file_content(self):
    #"دالة تقرأ الملف البرمجي وترجعه كنص لعرضه في Prism.js"
        if not self.file_submission:
            return ""

        # قائمة بالامتدادات التي نقبل قراءتها كنص وتلوينها
        text_extensions = ['.py', '.c', '.cpp', '.java', '.html', '.css', '.js', '.sql', '.txt']
        ext = os.path.splitext(self.file_submission.name)[1].lower()

        # إذا كان الملف ليس من الأنواع النصية (مثل PDF أو ZIP)، لا تحاول قراءته
        if ext not in text_extensions:
            return "هذا الملف مخصص للتحميل أو العرض كوثيقة، وليس للعرض البرمجي المباشر."

        try:
            # نفتح الملف للقراءة الثنائية أولاً للتعامل مع أي تشفير
            with self.file_submission.open('rb') as f:
                content = f.read()
                return content.decode('utf-8')
        except (UnicodeDecodeError, Exception):
            return "تعذر فك تشفير محتوى الملف. تأكد من حفظه بتنسيق UTF-8."
    

    # -----------------------------
    #   دالة تجميع وتخزين المقاييس
    # -----------------------------
    def calculate_behavioral_metrics(self):
        from api.models import Evaluation
        evaluation, created = Evaluation.objects.get_or_create(submission=self)

        evaluation.adherence_score = self.calc_adherence_score()
        evaluation.withdrawal_score = self.calc_withdrawal_score()
        evaluation.completion_speed_ratio = self.calc_completion_speed()
        evaluation.persistence_index = self.calc_persistence_index()

        # مثال لحساب soft_score
        scores = [
            evaluation.adherence_score or 0,
            evaluation.withdrawal_score or 0,
        ]
        evaluation.soft_score = sum(scores)

        evaluation.soft_skills_details = {
        'adherence': evaluation.adherence_score,
        'speed': evaluation.completion_speed_ratio,
        'persistence': evaluation.persistence_index,
        'withdrawal': evaluation.withdrawal_score
        }

        evaluation.save()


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


# 6. المهارات التقنية (لغات وإطارات عمل)
class Skill(models.Model):
    CATEGORY_CHOICES = [
        ('lang', 'Programming Language'),  # ستظهر بالأزرق
        ('frame', 'Framework/Tech'),       # ستظهر بالأخضر
    ]
    name = models.CharField(max_length=50, unique=True)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES)

    def __str__(self):
        return f"{self.name} ({self.category})"
    
# 7. الاهتمامات الوظيفية
class Interest(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name
    
# 7. ملف الخريج (التوسعة الأساسية للمعلومات)
class GraduateProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    
    # المعلومات الأساسية (Editable Info)
    full_name = models.CharField(max_length=255, null=True, blank=True)
    bio = models.TextField(null=True, blank=True, help_text="لتحليل Gemini")
    location = models.CharField(max_length=100, null=True, blank=True)
    
    # روابط التواصل
    linkedin_url = models.URLField(null=True, blank=True)
    github_url = models.URLField(null=True, blank=True)
    website_url = models.URLField(null=True, blank=True)

    # المهارات واللغات
    skills = models.ManyToManyField(Skill, blank=True)
    career_interests = models.ManyToManyField(Interest, blank=True)
    
    work_preference = models.CharField(max_length=20, null=True, blank=True) # Remote, On-site..
    job_type_preference = models.CharField(max_length=20, null=True, blank=True) # Full-time, Internship..
    
    
    def is_complete(self):
        return all([
            self.full_name,
            self.bio,
            self.skills.exists(),
            self.career_interests.exists(),      
            self.education.exists()    
        ])
    
    def __str__(self):
        return f"Profile: {self.user.username}"

# 8. الخلفية الأكاديمية (علاقة 1 إلى متعدد)
class Education(models.Model):
    profile = models.ForeignKey(GraduateProfile, on_delete=models.CASCADE, related_name='education')
    university = models.CharField(max_length=200)
    specialization = models.CharField(max_length=200)
    graduation_year = models.IntegerField()

# 9. المشاريع الخارجية والشهادات
class ExternalProject(models.Model):
    profile = models.ForeignKey(GraduateProfile, on_delete=models.CASCADE, related_name='external_projects')
    title = models.CharField(max_length=200)
    description = models.TextField()
    link = models.URLField(null=True, blank=True)


    

