from rest_framework.renderers import JSONRenderer

class CustomRenderer(JSONRenderer):
    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = renderer_context.get('response')
        
        if response.status_code >= 200 and response.status_code < 300:
            formatted_render = {
                'success': True,
                'status': response.status_code,
                'message': 'Operation successful',
                'data': data,
                'error': None
            }
        else:
            # في حال وجود خطأ
            formatted_render = {
                'success': False,
                'status': response.status_code,
                'message': 'An error occurred',
                'data': None,
                'error': data # تفاصيل الخطأ تظهر هنا
            }
            
        return super(CustomRenderer, self).render(formatted_render, accepted_media_type, renderer_context)