import os, uuid, PyPDF2
from io import BytesIO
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


class User(AbstractUser):
    ROLE_CHOICES = [
        ('graduate', 'Graduate'),
        ('company', 'Company'),
        ('admin', 'Admin'),
    ]
    # هذا هو الحقل الوحيد والأساسي للاسم الكامل في النظام
    full_name = models.CharField(max_length=200, null=True, blank=True, verbose_name="الاسم الكامل")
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
    deadline = models.DateTimeField(null=True, blank=True) 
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
        if not self.deadline:
            return 0
        
        today = timezone.now().date() 
        deadline_date = self.deadline.date() if hasattr(self.deadline, 'date') else self.deadline
        delta = deadline_date - today
        return max(0, delta.days)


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
        help_text="المسموح: ملفات PDF، صور (JPG, JPEG, PNG)، أو ملفات برمجية بحد أقصى 5MB"
    )

    # حالات خاصة
    withdrawal_reason = models.TextField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'task')

    def __str__(self):
        return f"{self.user.username} - {self.task.title} ({self.status})"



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
        # تحديد الحقل الصحيح (تأكدي من الاسم في المودل عندك)
        file_field = self.file_submission if hasattr(self, 'file_submission') else self.file_answer
        
        if not file_field:
            return ""

        ext = os.path.splitext(file_field.name)[1].lower()

        # صورة
        if ext in ['.png', '.jpg', '.jpeg']:
            return ""

        #  PDF
        if ext == '.pdf':
            try:
                pdf_file = file_field.open('rb')
                pdf_reader = PyPDF2.PdfReader(BytesIO(pdf_file.read()))
                text_content = ""
                for page in pdf_reader.pages:
                    text_content += page.extract_text() or ""
                pdf_file.close()
                return text_content if text_content.strip() else "الملف PDF فارغ أو عبارة عن صور فقط."
            except Exception as e:
                return f"حدث خطأ أثناء استخراج النص من PDF: {str(e)}"

        
        # الملفات البرمجية والنصية
        text_extensions = ['.py', '.c', '.cpp', '.java', '.html', '.css', '.js', '.sql', '.txt', '.php']
        if ext in text_extensions:
            try:
                with file_field.open('rb') as f:
                    return f.read().decode('utf-8', errors='ignore')
            except:
                return "تعذر قراءة الملف النصي."

        return f"نوع الملف ({ext}) غير مدعوم للتحليل النصي التلقائي."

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
    
    ai_endorsement = models.TextField(null=True, blank=True)
    
    def is_complete(self):
        return all([
            self.user.full_name,
            self.bio,
            self.skills.exists(),
            self.career_interests.exists(),      
            self.education.exists()    
        ])
    
    def __str__(self):
        return f"Profile: {self.user.username}"
    
# جدول ملف الشركة
class CompanyProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='company_profile')
    description = models.TextField(null=True, blank=True, verbose_name="عن الشركة")
    website = models.URLField(null=True, blank=True, verbose_name="الموقع الإلكتروني")
    linkedin_url = models.URLField(null=True, blank=True, verbose_name="رابط LinkedIn")
    industry = models.CharField(max_length=100, null=True, blank=True, verbose_name="قطاع العمل")
    location = models.CharField(max_length=100, null=True, blank=True, verbose_name="المقر الرئيسي")

    def __str__(self):
        return self.user.full_name
    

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