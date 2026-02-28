from django.core.exceptions import PermissionDenied
from functools import wraps

def role_required(allowed_roles=[]):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # 1. التأكد من تسجيل الدخول
            if not request.user.is_authenticated:
                raise PermissionDenied
            
            # 2. التأكد من أن دور المستخدم ضمن الأدوار المسموحة
            if request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                raise PermissionDenied
        return _wrapped_view
    return decorator