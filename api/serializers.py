from rest_framework import serializers
from .models import User, Task, Submission, Evaluation, PortfolioEntry

# 1. مترجم بيانات المستخدم
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'full_name', 'email', 'role'] # استبدلنا company_name بـ full_name

# 2. مترجم بيانات المهام
class TaskSerializer(serializers.ModelSerializer):
    # لجعل اسم المنشئ يظهر بدلاً من رقمه فقط (اختياري)
    created_by_name = serializers.ReadOnlyField(source='created_by.full_name') # استبدال first_name بـ full_name

    class Meta:
        model = Task
        fields = '__all__' # تعني إظهار كافة الحقول الموجودة في المودل

# 3. مترجم بيانات التسليمات
class SubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Submission
        fields = '__all__'

# 4. مترجم بيانات التقييم
class EvaluationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evaluation
        fields = '__all__'

# 5. مترجم بيانات معرض الأعمال
class PortfolioEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioEntry
        fields = '__all__'