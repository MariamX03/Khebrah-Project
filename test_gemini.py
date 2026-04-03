import requests
import json

# 1. الإعدادات
API_KEY = "AIzaSyD_YD4QXKcLQk9sawL_qmKnmRb8eQDfhFg"
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent?key={API_KEY}"

# 2. البيانات: طلب الـ JSON مباشرة في النص
payload = {
    "contents": [{
        "parts": [{
            "text": "بصفتك مقيم تقني، قيم الإجابة: 'def add(a, b): return a + b'. أعطني النتيجة بصيغة JSON حصراً تحتوي على المفاتيح التالية: score, feedback, strengths, improvements. لا تضع أي نص خارج أقواس الـ JSON."
        }]
    }]
    # تم حذف generationConfig تماماً لتجنب خطأ 400
}

headers = {'Content-Type': 'application/json'}

print("--- محاولة الاتصال بنمط النص المباشر ---")

try:
    response = requests.post(url, headers=headers, data=json.dumps(payload))
    response_data = response.json()
    
    if response.status_code == 200:
        # استخراج النص الخام
        raw_text = response_data['candidates'][0]['content']['parts'][0]['text']
        
        # تنظيف النص في حال أضاف الذكاء الاصطناعي علامات ```json
        clean_json = raw_text.replace('```json', '').replace('```', '').strip()
        
        result = json.loads(clean_json)
        
        print("✅ تم الاتصال بنجاح أخيراً!")
        print("-" * 30)
        print(json.dumps(result, indent=4, ensure_ascii=False))
        print("-" * 30)
    else:
        print(f"❌ خطأ من السيرفر ({response.status_code}): {response_data}")

except Exception as e:
    print(f"❌ حدث خطأ في الكود: {e}")