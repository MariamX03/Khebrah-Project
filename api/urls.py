<<<<<<< HEAD
from django.urls import path
from . import views

urlpatterns = [
    # صفحة إدارة المهام
    path('tasks/manage/', views.manage_tasks_view, name='manage_tasks'),

    # إنشاء مهمة
    path('tasks/create/', views.create_task_view, name='create_task'),

    # حفظ مهمة
    path('tasks/save/', views.save_task_view, name='save_task'),

    # تعديل مهمة
    path('tasks/edit/<int:task_id>/', views.edit_task_view, name='edit_task'),

    # أرشفة مهمة
    path('tasks/archive/<int:task_id>/', views.archive_task_view, name='archive_task'),

    # حذف مهمة
    path('tasks/delete/<int:task_id>/', views.delete_task_view, name='delete_task'),
]
=======
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, TaskViewSet, SubmissionViewSet
from . import views

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'tasks', TaskViewSet)
router.register(r'submissions', SubmissionViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('tasks/archive/<int:task_id>/', views.archive_task_view, name='archive_task'),
]
>>>>>>> 5d881f0e71dda66ff1b253282bfaa0dd22b52082
