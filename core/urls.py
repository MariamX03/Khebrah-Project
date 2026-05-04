from django.contrib import admin
from django.urls import path, include
from api import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # روابط الـ API (الموجودة في الملف الفرعي)
    path('api/v1/', include('api.urls')),

    # اللغة
    path('i18n/', include('django.conf.urls.i18n')),

    # 1. صفحات الواجهة الأمامية والتحقق
    path('', views.landing_page, name='landing_page'),
    path('home/', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    path('account-selection/', views.account_selection, name='account_selection'),
    path('register/graduate/', views.graduate_register, name='graduate_register'),
    path('register/company/', views.company_register, name='company_register'),

    # 2. روابط الشركة (Company)
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('tasks/manage/', views.manage_tasks_view, name='manage_tasks'),
    path('candidates/review/', views.candidate_review_view, name='candidate_review'),
    path('company/profile/', views.company_profile, name='company_profile'),
    path('candidates/portfolio/<int:graduate_id>/', views.company_view_graduate_portfolio, name='view_candidate_portfolio'),
    


    # لاحظ هنا: مسار واحد للإنشاء والتعديل (إذا وجد ID فهو تعديل، وإذا لم يوجد فهو إنشاء)
    path('tasks/create/', views.create_task_view, name='create_task'),
    path('tasks/edit/<int:task_id>/', views.create_task_view, name='edit_task'),
    
    path('tasks/archive/<int:task_id>/', views.archive_task_view, name='archive_task'),
    path('tasks/delete/<int:task_id>/', views.delete_task_view, name='delete_task'),
    
    # 3. روابط الخريج (Graduate)
    path('tasks/', views.task_list_view, name='task_list'),
    path('task/start/<int:task_id>/', views.start_task, name='start_task'),
    path('task/session/<int:task_id>/', views.task_session_view, name='task_session'),
    path('task/withdraw/<int:task_id>/', views.withdraw_task, name='withdraw_task'),
    path('profile/', views.graduate_profile, name='graduate_profile'),
    path('drafts/', views.drafts_list_view, name='drafts_list'),
    path('graduate/progress/', views.graduate_portfolio_view, name='graduate_progress'),

    path('task/loading/<int:submission_id>/', views.loading_page_view, name='loading_page'),
    path('task/check-status/<int:submission_id>/', views.check_status_view, name='check_status'),
    path('task/result/<int:submission_id>/', views.task_result_view, name='assessment_results'),

    path('task/retry/<int:submission_id>/', views.retry_evaluation_view, name='retry_evaluation'),
]

# ربط ملفات الميديا والستايل
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
  