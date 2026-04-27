from django.contrib import admin
from .models import *

@admin.register(GraduateProfile)
class GraduateProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'location')
    search_fields = ('full_name', 'user__email')

@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ('submission', 'score', 'technical_score', 'soft_score', 'evaluated_at')
    list_filter = ('score',)

admin.site.register(User)
admin.site.register(Task)
admin.site.register(Submission)
admin.site.register(Skill)
admin.site.register(Interest)
admin.site.register(Education)
admin.site.register(ExternalProject)
admin.site.register(PortfolioEntry)





