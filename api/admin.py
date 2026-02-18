from django.contrib import admin
from .models import User, Task, Submission, Evaluation, PortfolioEntry

# تسجيل الجداول لتظهر في صفحة الإدارة
admin.site.register(User)
admin.site.register(Task)
admin.site.register(Submission)
admin.site.register(Evaluation)
admin.site.register(PortfolioEntry)