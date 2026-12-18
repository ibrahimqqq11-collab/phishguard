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

## لو عايز تغيّر المفتاح بعدين
من صفحة الـ app: **⋮ → Settings → Secrets**، عدّل، ودوس **Save**. الـ app هيعمل restart لوحده.

## ملاحظات مهمة للديمو
- أي `git push` على `main` بيحدّث الموقع أوتوماتيك.
- الـ app المجاني بينام لو محدش فتحه كام يوم. افتحه **قبل المناقشة بـ 10 دقايق** ودوس "Yes, get this app back up".
- الـ History (SQLite) بيتمسح لما الـ app يعمل restart على السيرفر المجاني. ده طبيعي في الديمو.
- Gemini المجاني ليه حد للطلبات في الدقيقة. لو وقف، الموقع هيكمل بالقواعد بس ويظهر رسالة صفرا. مش هيقع.
- محتاج نسخة احتياطية؟ شغّله على اللابتوب: `streamlit run app.py`.
