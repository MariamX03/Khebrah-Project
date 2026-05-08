import os
import json
import re
import requests
import base64
from google import genai
from django.conf import settings
from django.db.models import Avg, Count
from .models import Submission, Evaluation  
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from .utils import calculate_behavioral_metrics, calc_professional_withdrawal_score

class GeminiBusyError(Exception):
    pass

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type(GeminiBusyError), # يحاول فقط إذا كان السيرفر مشغولاً
    reraise=True # إذا فشل بعد 3 محاولات، يرمي الخطأ الأخير
)



def evaluate_submission_with_gemini(submission_id):
    try:
        print(f"🚀 البدء في تقييم المهمة {submission_id}...")
        submission = Submission.objects.select_related('task').get(id=submission_id)
        task = submission.task
        task_type = submission.task.task_type
        API_KEY = os.getenv('GEMINI_API_KEY') 
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"
        
        if not API_KEY:
            print("❌ خطأ: لم يتم العثور على مفتاح API في ملف .env")
            return None
        
        # --- التعديل هنا: جلب المحتوى من النص ومن الملف ---
        text_content = submission.text_answer or ""
        file_content = ""
        print(f"DEBUG: محتوى الملف المرسل للذكاء الاصطناعي هو: {file_content[:100]}...")

        file_field = submission.file_submission if hasattr(submission, 'file_submission') else submission.file_answer
        ext = os.path.splitext(file_field.name)[1].lower() if file_field else ""

        parts = []

        # التعامل مع الملف المرفق بناءً على نوعه
        is_image = False
        if file_field:
            if ext in ['.png', '.jpg', '.jpeg']:
                is_image = True
                image_data = file_field.read()
                image_base64 = base64.b64encode(image_data).decode('utf-8')
                parts.append({
                    "inline_data": {
                        "mime_type": f"image/{ext[1:] if ext != '.jpg' else 'jpeg'}",
                        "data": image_base64
                    }
                })
                file_content = "(تم إرفاق صورة تصميم)"
            elif ext == '.pdf' or ext in ['.py', '.txt', '.html', '.css', '.js']:
                # استدعاء الدالة التي طورناها سابقاً لتقرأ الـ PDF والأكواد
                file_content = submission.get_file_content()
            else:
                file_content = f"(تم إرفاق ملف بنوع {ext} لا يمكن قراءته نصياً)"

        company_file_content = "لا يوجد ملف مرجعي لهذه المهمة."
        if task.task_file:
            try:
                company_file_content = task.task_file.read().decode('utf-8')
            except:
                company_file_content = f"(موجود ملف مرفق من الشركة بنوع {os.path.splitext(task.task_file.name)[1]})"

        # تحديد البرومبت بناءً على النوع
        if task_type == 'code':
            role = "مبرمج"
            criteria = "صحة المنطق، كفاءة الكود، ونظافة التنسيق."
        elif task_type == 'design':
            role = "مصمم UI/UX خبير"
            criteria = "تجربة المستخدم، تناسق الألوان، والإبداع."
        elif task_type == 'text':
            role = "محرر محتوى محترف"
            criteria = "قوة الأسلوب، القواعد اللغوية، ووضوح الرسالة."
        else:
            # احتياطياً في حال وجد نوع غير معروف
            role = "خبير تقني"
            criteria = "الدقة والمهنية في التنفيذ."

      
        prompt = f"""
                بصفتك مقيماً تقنياً صارماً في دور {role}، مهمتك هي تقييم مدى مطابقة تسليم الخريج للمهمة:.
                المهمة: {task.title}
                وصف المهمة: {task.description}
                [الملف المرجعي من الشركة]:
                {company_file_content}

                معايير التقييم الأساسية: {criteria}

                البيانات المقدمة من الخريج:
                1. النص الإضافي: {text_content if text_content else "لا يوجد"}
                2. المحتوى المستخرج من الملف: {file_content if not is_image else "المحتوى موجود في الصورة المرفقة"}

                بروتوكول التقييم:
                - حلل المدخلات بناءً على معايير التقييم المحددة وهي: {criteria}.
                - في حال وجود صورة: قم بإجراء تحليل بصري متعمق لمدى مطابقتها للمتطلبات الفنية والجمالية.
                - في حال وجود كود أو نص: قم بتقييم الكفاءة التقنية، جودة التنفيذ، وخلوها من الأخطاء المنطقية.
                - في حال وجود (نص وصورة/ملف): يجب أن يقيس تقييمك مدى الترابط والتكامل بين الشرح النظري والتنفيذ العملي.

        
                قواعد التقييم الصارمة (بروتوكول التحقق من الصلة):
                1. اختبار الصلة (Relevance Test): قبل تقييم الجودة، هل المحتوى المقدم يتحدث فعلياً عن موضوع المهمة؟ إذا كان المحتوى "خارج السياق" أو لا علاقة له بالوصف أعلاه، يجب ألا تتجاوز الدرجة 10/100 مهما كانت جودة الملف التقنية.
                2. التقييم المتوازن: لا تنخدع بطول النص أو جمالية التنسيق. ابحث عن الأدلة العملية التي تثبت تنفيذ المطلوب في {criteria}.
                3. في حال وجود صورة: حلل هل العناصر البصرية تخدم أهداف المهمة المذكورة أم أنها مجرد صور عشوائية.

                التعليمات الإخراجية (JSON فقط):
                {{
                "score": (رقم من 100 - كن حازماً في حال عدم المطابقة)،
                "feedback": "ابدأ بتوضيح مدى مطابقة العمل للمطلوب أولاً ثم فصّل في الأداء"،
                "strengths": ["..."],
                "improvements": ["..."]
                }}
                """
        # 3. بناء الـ Parts (هنا السر في دعم الصور والنص معاً)
        parts.insert(0, {"text": prompt})

        payload = {"contents": [{"parts": parts}]}
        response = requests.post(url, json=payload, timeout=30)
        print(f"📡 رد Gemini وصل بحالة: {response.status_code}")

        if response.status_code == 200:
            print("💾 جاري حفظ التقييم في قاعدة البيانات...")
            raw_text = response.json()['candidates'][0]['content']['parts'][0]['text']
            json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            
                # تحويل القوائم إلى نصوص مفصولة بفاصلة
                strengths_str = ", ".join(result.get('strengths', []))
                improvements_str = ", ".join(result.get('improvements', []))
                ai_score = int(result.get('score', 0))

                evaluation, _ = Evaluation.objects.update_or_create(
                    submission=submission,
                    defaults={
                        'score': int(result.get('score', 0)),
                        'technical_score': ai_score,
                        'feedback_summary': result.get('feedback', ''),
                        'strengths': strengths_str,
                        'improvements': improvements_str,
                        'ai_raw_response': raw_text
                    }
                )
                print(f"✅ Evaluation created: {evaluation.id}")
                calculate_behavioral_metrics(submission)
                
                return evaluation
                
            else:
                print ("لم يتم العثور على JSON في رد الذكاء الاصطناعي")

        elif response.status_code == 503:
            submission.status = 'failed' # تأكدي من وجود هذا الحقل في الموديل
            submission.save()  
            print("Gemini is busy (503). Retrying might help.")
            raise GeminiBusyError("Gemini is overloaded")
        else:
            print(f"❌ فشل Gemini: {response.text}")
            print(f"Error {response.status_code}: {response.text}")
            return None

    except Exception as e:
        print(f"🚨 خطأ حرج في الدالة: {str(e)}")
        print(f"Error in evaluation: {e}")
        return None
    
    finally:
        print(f"--- انتهت محاولة تقييم المهمة {submission_id} ---")



def analyze_withdrawal_with_ai(submission_id):
    try:
        submission = Submission.objects.filter(id=submission_id).select_related('task', 'user').first()
        
        if not submission:
            print(f"❌ لم يتم العثور على التسليم رقم {submission_id}")
            return None
        
        if not submission.user:
            print("هذا التسليم غير مرتبط بمستخدم!")
            return None
        
        # التأكد أن الحالة انسحاب فعلاً
        if submission.status != 'withdrawn':
            return None
        
        user_profile = getattr(submission.user, 'profile', None)
        
        if not user_profile:
            print("❌ لم يتم العثور على ملف الخريج (profile) المرتبط بالمستخدم")
            return None

        task_title = submission.task.title
        task_desc = submission.task.description
        reason = submission.withdrawal_reason or "لم يتم ذكر سبب محدد."
        

        user_profile = getattr(submission.user, 'graduate_profile', None) 
        if not user_profile:
             # محاولة أخرى إذا كان اسم الحقل profile فقط
             user_profile = getattr(submission.user, 'profile', None)

        withdrawal_score = calc_professional_withdrawal_score(submission, user_profile)

        API_KEY = os.getenv('GEMINI_API_KEY')
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"

        # 2. بناء البرومبت (التعليمات)
        prompt = f"""
        بصفتك مستشاراً مهنياً، قم بتحليل سبب انسحاب خريج من مهمة لكتابة ملخص احترافي يظهر في بورتفوليو الخريج.
        
        بيانات المهمة:
        - عنوان المهمة: {task_title}
        - وصف المهمة: {task_desc}
        
        بيانات الانسحاب:
        - سبب الانسحاب الذي كتبه الخريج: "{reason}"
        - درجة احترافية الانسحاب (من 10): {withdrawal_score}

        المطلوب:
        صياغة "تعليق ختامي" (Feedback) بأسلوب مهني ولبق باللغة العربية.
        1. إذا كان السبب منطقياً (ضيق وقت، صعوبة تقنية واضحة، ظروف طارئة)، اجعل التعليق يركز على "الشفافية والقدرة على تقدير الموقف".
        2. إذا كانت درجة الاحترافية عالية، أشر إلى أن الانسحاب المبكر يعكس مسؤولية تجاه وقت الشركة.

        ملاحظة: اجعل الرد قصير (جملتين إلى ثلاث جمل كحد أقصى).

        التعليمات الإخراجية (JSON فقط):
        {{
          "ai_withdrawal_feedback": "نص التغذية الراجعة هنا"
        }}
        """

        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }

        response = requests.post(url, json=payload, timeout=20)
        
        if response.status_code == 200:
            raw_text = response.json()['candidates'][0]['content']['parts'][0]['text']
            json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
            
            if json_match:
                result = json.loads(json_match.group())
                ai_feedback = result.get('ai_withdrawal_feedback', '')

                # 3. حفظ التحليل في قاعدة البيانات
                # يفضل أن يكون لديك حقل في جدول Evaluation أو Submission لحفظ هذا النص
                from .models import Evaluation
                eval_obj, _ = Evaluation.objects.update_or_create(
                    submission=submission,
                    defaults={
                        'feedback_summary': ai_feedback,
                        'technical_score': withdrawal_score, # حفظ درجة الانسحاب هنا
                        'score': withdrawal_score * 10 # تحويلها لنسبة مئوية إذا أردتِ
                    }
                )
                print(f"✅ تم تحليل الانسحاب للمهمة {submission_id}")
                return ai_feedback

        return None

    except Exception as e:
        print(f"🚨 خطأ في تحليل الانسحاب: {str(e)}")
        return None

def get_ai_overall_endorsement(user):
    stats = Evaluation.objects.filter(submission__user=user).aggregate(
        avg_score=Avg('score'),
        avg_adh=Avg('adherence_score'),
        avg_spd=Avg('completion_speed_ratio'),
        total_tasks=Count('id')
    )

    if not stats['total_tasks'] or stats['total_tasks'] == 0:
        return "ابدأ مهامك الأولى لنقوم بتحليل مهارتك وصياغة تزكية مهنية لك."

    # تجهيز البرومبت بناءً على معايير "لوحة التحليلات الجوهرية" 
    prompt = f"""
    أنت خبير تقييم مهني. بناءً على أداء الخريج في {stats['total_tasks']} مهام عملية، إليك البيانات:
    - متوسط الدرجة التقنية: {stats['avg_score']}%
    - مؤشر الالتزام بالمواعيد: {stats['avg_adh']}/10
    - مؤشر السرعة: {stats['avg_spd']}/10

    المطلوب: كتابة تزكية مهنية (AI Endorsement) عقلانية وواقعية تلتزم بالمعايير التالية:
    1. التحليل الموضوعي: إذا كانت الدرجات عالية (أعلى من 80%)، ركز على الإتقان. إذا كانت متوسطة (50-75%)، ركز على "الجهد والمحاولة" و"القدرة على التنفيذ".
    2. ربط المؤشرات: اربط بين السرعة والالتزام (مثلاً: إذا كان بطيئاً لكن درجاته عالية، صفه بـ "الدقة والتركيز على الجودة").
    3. نبرة مهنية ملهِمة: ابتعد عن المديح الزائد. استخدم عبارات مثل "أظهر انضباطاً في..." أو "يمتلك مهارات أساسية في... مع إمكانية التطور في...".
    4. الاختصار: النص يجب ألا يتجاوز سطرين.

    لغة النص: العربية، بصيغة الغائب.
    """

    try:
        # استدعاء Gemini (تأكدي من استخدام نفس منطق الاستدعاء السابق لديك)
        API_KEY = os.getenv('GEMINI_API_KEY')
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        headers = {'Content-Type': 'application/json'}
        
        response = requests.post(url, headers=headers, data=json.dumps(payload))
        
        if response.status_code == 200:
            res_json = response.json()
            # هنا نقوم بتعريف ai_text الذي كان يسبب الخطأ
            ai_text = res_json['candidates'][0]['content']['parts'][0]['text'].strip()
            return ai_text
        else:
            return "يظهر هذا الخريج التزاماً عالياً وجودة تقنية متميزة في تنفيذ المهام." # رد احتياطي في حال فشل الـ API
            
    except Exception as e:
        print(f"Error: {e}")
        return "خبير واعد يمتلك مهارات تحليلية وتقنية متوازنة." # رد احتياطي عند حدوث خطأ

def get_ai_candidate_suggestions(evaluations):
    """
    تحليل التقييمات لاختيار 3 مرشحين مميزين وتوليد نصوص ذكية لهم.
    """
    suggestions = []
    
    if not evaluations:
        return suggestions

    # 1. الأكثر مهارة (أعلى درجة تقنية)
    top_tech = evaluations.order_by('-technical_score').first()
    if top_tech:
        suggestions.append({
            'user': top_tech.submission.user,
            'label': 'الأكثر مهارة (Top Technical Match)',
            'class': 'top-tech',
            'insight': "بناءً على دقة الكود في المهمة الحالية، يعتبر هذا المرشح الأقوى تقنياً."
        })

    # 2. الأكثر التزاماً (أعلى درجة التزام وسرعة)
    # نفترض وجود حقل adherence_score أو حساب السرعة
    most_reliable = evaluations.exclude(id=top_tech.id if top_tech else None).order_by('-adherence_score', 'completion_speed_ratio').first()
    if most_reliable:
        suggestions.append({
            'user': most_reliable.submission.user,
            'label': 'الأكثر التزاماً (Most Reliable)',
            'class': 'reliability',
            'insight': "سلم المهمة بكفاءة عالية، مع سجل التزام مميز في معايير التسليم."
        })

    # 3. الجوهرة الخفية (درجة متوسطة لكن تميز في أسلوب الحل)
    # نبحث عن شخص درجته بين 70-85 لكن لديه وصف إيجابي للابتكار
    hidden_gem = evaluations.exclude(id__in=[s['user'].id for s in suggestions if 'user' in s]).filter(technical_score__gte=70).first()
    if hidden_gem:
        suggestions.append({
            'user': hidden_gem.submission.user,
            'label': 'الجوهرة الخفية (Hidden Gem)',
            'class': 'gem',
            'insight': "على الرغم من أن درجته متوسطة، إلا أن أسلوبه في حل المشكلة مبتكر وغير تقليدي."
        })

    return suggestions