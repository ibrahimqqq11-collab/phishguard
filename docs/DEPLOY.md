# النشر على Streamlit Community Cloud 🚀

مجاني وبياخد حوالي 5 دقايق.

## قبل ما تبدأ
- الكود متقفل على GitHub (الـ repo `phishguard`).
- معاك مفتاح Gemini من https://aistudio.google.com/apikey

## الخطوات

1. ادخل على https://share.streamlit.io واعمل **Sign in with GitHub** (ووافق إن Streamlit يشوف الـ repos).
2. دوس **Create app** ← **Deploy a public app from GitHub**.
3. املأ:
   - **Repository:** `ibrahimqqq11-collab/phishguard`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** اختار اسم سهل، مثلًا `phishguard-eg`
4. دوس **Advanced settings**:
   - **Python version:** اختار 3.12
   - **Secrets:** الصق السطر ده (بمفتاحك):
     ```toml
     GEMINI_API_KEY = "AIza...المفتاح بتاعك"
     SAFE_BROWSING_API_KEY = "مفتاح Safe Browsing (اختياري)"
     ```
5. دوس **Deploy** واستنى دقيقتين لحد ما المكتبات تتسطب.
6. خد اللينك (مثلًا `https://phishguard-eg.streamlit.app`).

## مفتاح Google Safe Browsing (اختياري)
1. ادخل [Google Cloud Console](https://console.cloud.google.com) واعمل مشروع جديد.
2. من **APIs & Services → Library** دوّر على **Safe Browsing API** ودوس **Enable**.
3. من **Credentials → Create credentials → API key**، وفي **API restrictions** اختار **Safe Browsing API** بس.
4. انسخ المفتاح وحطه في Secrets باسم `SAFE_BROWSING_API_KEY`.

من غير المفتاح ده الموقع شغال عادي، بس مش هيسأل جوجل عن اللينكات.

## فحص Gmail أوتوماتيك (اختياري)
السكريبت `gmail_watch.py` بيقرا الإيميلات اللي وصلت في آخر يوم، يحللها بنفس الـ 4 Agents، ويبعت ريبورت لكل إيميل. الإيميل اللي اتفحص بياخد Label اسمه `PhishGuard` عشان ميتفحصش تاني.

1. لازم حساب جوجل يكون عليه **2-Step Verification**.
2. من [App passwords](https://myaccount.google.com/apppasswords) اعمل باسورد جديد باسم `PhishGuard` وانسخه.
3. في GitHub: **Settings → Secrets and variables → Actions → New repository secret** وضيف:
   - `GMAIL_ADDRESS`: الإيميل.
   - `GMAIL_APP_PASSWORD`: الـ App Password.
   - `REPORT_TO` (اختياري): الإيميل اللي يوصله الريبورت. لو مش موجود، الريبورت بيروح لنفس الإيميل.
   - `GEMINI_API_KEY` و `SAFE_BROWSING_API_KEY` (اختياري): نفس مفاتيح الموقع.
4. من **Actions → gmail-watch**:
   - **Run workflow**: يفحص دلوقتي.
   - **⋯ → Disable workflow**: إيقاف.
   - **⋯ → Enable workflow**: تشغيل تاني. بيشتغل لوحده كل 10 دقايق تقريبًا.

ملاحظات:
- الأفضل تعمل إيميل مخصوص للتجربة، لأن نص الإيميلات بيتبعت لـ Gemini عشان يتحلل.
- الـ App Password بيدّي دخول كامل على الإيميل. متحطوش غير في GitHub Secrets، ولو اتسرب امسحه من نفس الصفحة.
- تاب **Gmail** في الموقع بيبيّن الإيميل المربوط، وفيه تشغيل/إيقاف، و"افحص دلوقتي"، وآخر النتايج. عشان يشتغل ضيف في Streamlit Secrets:
  `GMAIL_ADDRESS` و `GMAIL_APP_PASSWORD` و `ADMIN_PASSWORD` (باسورد تختاره إنت عشان محدش غيرك يدخل التاب ده، لأن الموقع عام).
- الإيقاف من الموقع بيعمل Label في Gmail اسمه `PhishGuard-Paused`، والسكريبت لما يلاقيه مش بيفحص حاجة.
- GitHub بيوقف الـ schedule لو الـ repo فضل 60 يوم من غير أي تعديل.

## لو عايز تغيّر المفتاح بعدين
من صفحة الـ app: **⋮ → Settings → Secrets**، عدّل، ودوس **Save**. الـ app هيعمل restart لوحده.

## ملاحظات مهمة للديمو
- أي `git push` على `main` بيحدّث الموقع أوتوماتيك.
- الـ app المجاني بينام لو محدش فتحه كام يوم. افتحه **قبل المناقشة بـ 10 دقايق** ودوس "Yes, get this app back up".
- الـ History (SQLite) بيتمسح لما الـ app يعمل restart على السيرفر المجاني. ده طبيعي في الديمو.
- Gemini المجاني ليه حد للطلبات في الدقيقة. لو وقف، الموقع هيكمل بالقواعد بس ويظهر رسالة صفرا. مش هيقع.
- محتاج نسخة احتياطية؟ شغّله على اللابتوب: `streamlit run app.py`.
