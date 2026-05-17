from rest_framework import serializers
from .models import User, Task, Submission, Evaluation

# 1. مترجم بيانات المستخدم
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'full_name', 'email', 'role']

# 2. مترجم بيانات المهام
class TaskSerializer(serializers.ModelSerializer):\
    created_by_name = serializers.ReadOnlyField(source='created_by.full_name') 

    
class Meta:
        model = Task
        fields = '__all__'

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
