from django.contrib import admin
from .models import *

# 1. تخصيص عرض المستخدمين
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['username', 'full_name', 'role', 'email'] #
    list_filter = ['role']

# 2. تخصيص عرض بروفايل الخريج
@admin.register(GraduateProfile)
class GraduateProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'get_full_name', 'location'] 
    def get_full_name(self, obj):
        return obj.user.full_name
    
    get_full_name.short_description = 'الاسم الكامل'

# 3. تخصيص عرض بروفايل الشركة
@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'industry', 'location')

    def display_name(self, obj):
        return obj.user.full_name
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
