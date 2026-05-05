from django.contrib import admin
from .models import *

# 1. تخصيص عرض المستخدمين
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['username', 'full_name', 'role', 'email'] #
    list_filter = ['role']

# 2. تخصيص عرض بروفايل الخريج (هنا حل المشكلة)
@admin.register(GraduateProfile)
class GraduateProfileAdmin(admin.ModelAdmin):
    # نضع 'get_full_name' بدلاً من 'full_name'[cite: 1]
    list_display = ['user', 'get_full_name', 'location'] 

    # هذه الدالة هي التي ستجلب الاسم من جدول User وتظهره في صفحة الخريج[cite: 1]
    def get_full_name(self, obj):
        return obj.user.full_name
    
    # لتغيير عنوان العمود في لوحة التحكم إلى "الاسم الكامل" بدلاً من اسم الدالة
    get_full_name.short_description = 'الاسم الكامل'

# 3. تخصيص عرض بروفايل الشركة
@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    # بدلاً من 'get_full_name'، سنستخدم دالة تجلب الاسم من اليوزر المرتبط
    list_display = ('display_name', 'industry', 'location')

    def display_name(self, obj):
        #obj هنا يمثل نسخة من CompanyProfile، نصل للاسم عبر اليوزر المرتبط به
        return obj.user.full_name
    
    # لتغيير عنوان العمود في لوحة التحكم إلى "اسم الشركة"
    display_name.short_description = 'اسم الشركة'


@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ('submission', 'score', 'technical_score', 'soft_score', 'evaluated_at')
    list_filter = ('score',)

#admin.site.register(User)
admin.site.register(Task)
admin.site.register(Submission)
admin.site.register(Skill)
admin.site.register(Interest)
admin.site.register(Education)
admin.site.register(ExternalProject)
admin.site.register(PortfolioEntry)







