from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# هذا الجزء فقط للـ API
router = DefaultRouter()
router.register(r'users', views.UserViewSet)
router.register(r'tasks', views.TaskViewSet)
router.register(r'submissions', views.SubmissionViewSet)

urlpatterns = [
    # هنا فقط روابط الـ API التلقائية
    path('', include(router.urls)),
    path('candidates/review/', views.candidate_review_view, name='candidate_review'),
    path('company/profile/', views.company_profile, name='company_profile'),
]
