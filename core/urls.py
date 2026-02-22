from django.contrib import admin
from django.urls import path, include
from api import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('api.urls')), # روابط الـ API والـ ViewSets

    # مسارات الواجهة الأمامية (Frontend) والتحقق
    path('', views.landing_page, name='landing_page'),
    path('home/', views.home_view, name='home'), # الصفحة اللي توجه المستخدم حسب دوره
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'), # أضفنا رابط تسجيل الخروج
    
    path('account-selection/', views.account_selection, name='account_selection'),
    path('register/graduate/', views.graduate_register, name='graduate_register'),
    path('register/company/', views.company_register, name='company_register'),
]

# ربط ملفات الميديا والملفات الساكنة (ضروري في مرحلة التطوير)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)