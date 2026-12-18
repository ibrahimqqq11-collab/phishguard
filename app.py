import json
import os
import uuid

import streamlit as st

if os.path.exists(".env"):
    with open(".env", encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"'))

from agents import get_gemini, read_screenshot
from database import clear_history, count_by_level, load_history, save_analysis
from graph import analyze

st.set_page_config(page_title="PhishGuard | كاشف رسائل النصب", page_icon="🛡️", layout="centered")

st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
  html, body, .stApp, .stMarkdown, .stTextArea textarea, .stTextInput input, label, p, li,
  h1, h2, h3, h4, button, .stTabs, .stExpander, .stAlert, .stCaption {
      font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif !important; }
  .stApp, .stMarkdown, .stTextArea textarea, .stTextInput input, label, p, li, h1, h2, h3, h4,
  .stTabs [data-baseweb="tab-list"], .stAlert, .stExpander { direction: rtl; text-align: right; }
  #MainMenu, footer { visibility: hidden; }
  .block-container { padding-top: 2rem; max-width: 820px; }
  .hero { background: linear-gradient(135deg, #0d47a1 0%, #1565c0 55%, #00897b 100%);
          border-radius: 18px; padding: 26px 28px; color: white; margin-bottom: 18px;
          box-shadow: 0 8px 24px rgba(13, 71, 161, .25); }
  .hero h1 { color: white; margin: 0; font-size: 2.1rem; font-weight: 800; }
  .hero p { color: #e3f2fd; margin: 6px 0 14px; font-size: 1.05rem; }
  .badge { display: inline-block; background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.3);
           border-radius: 999px; padding: 3px 12px; margin: 0 0 6px 6px; font-size: .85rem; color: white; }
  .result-card { border-radius: 18px; padding: 22px; margin: 14px 0; display: flex; gap: 22px;
                 align-items: center; direction: rtl; border: 1px solid #e6e9ef; background: #fff;
                 box-shadow: 0 4px 18px rgba(0,0,0,.06); }
  .gauge { width: 132px; min-width: 132px; height: 132px; border-radius: 50%; display: flex;
           align-items: center; justify-content: center; }
  .gauge-inner { width: 102px; height: 102px; border-radius: 50%; background: white; display: flex;
                 flex-direction: column; align-items: center; justify-content: center; }
  .gauge-score { font-size: 2.1rem; font-weight: 800; line-height: 1; }
  .gauge-max { font-size: .8rem; color: #78909c; }
  .level-title { font-size: 1.6rem; font-weight: 800; margin: 0 0 4px; }
  .level-sub { color: #546e7a; margin: 0; font-size: .98rem; line-height: 1.7; }
  .agent-card { border: 1px solid #e6e9ef; border-radius: 14px; padding: 14px; background: #fafbfd;
                direction: rtl; text-align: right; min-height: 128px; }
  .agent-name { font-weight: 700; font-size: .95rem; margin-bottom: 6px; color: #263238; }
  .agent-score { font-size: 1.5rem; font-weight: 800; }
  .agent-meta { color: #78909c; font-size: .8rem; }
  .bar { height: 7px; border-radius: 99px; background: #e6e9ef; margin: 8px 0 6px; overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 99px; }
  .reason { background: #fff3e0; border-right: 4px solid #ef6c00; border-radius: 8px; padding: 8px 12px;
            margin: 6px 0; direction: rtl; text-align: right; color: #4e342e; }
  .reason.safe { background: #e8f5e9; border-right-color: #2e7d32; color: #1b5e20; }
  .tip { background: #e3f2fd; border-radius: 8px; padding: 8px 12px; margin: 6px 0; direction: rtl;
         text-align: right; color: #0d47a1; }
  .section-title { font-weight: 800; font-size: 1.15rem; margin: 18px 0 6px; direction: rtl; text-align: right; }
  .history-row { display: flex; gap: 10px; align-items: center; border-bottom: 1px solid #eef0f4;
                 padding: 9px 2px; direction: rtl; }
  .pill { border-radius: 999px; color: white; padding: 2px 10px; font-size: .8rem; font-weight: 700;
          white-space: nowrap; }
  .muted { color: #78909c; font-size: .82rem; white-space: nowrap; }
  .footer { text-align: center; color: #90a4ae; font-size: .85rem; margin-top: 30px; direction: rtl; }
  code { direction: ltr; }
  @media (max-width: 640px) { .result-card { flex-direction: column; text-align: center; }
                              .hero h1 { font-size: 1.6rem; } }
</style>
""", unsafe_allow_html=True)

COLORS = {"Safe": "#2e7d32", "Suspicious": "#ef8f00", "High Risk": "#c62828"}
ICONS = {"Safe": "✅", "Suspicious": "⚠️", "High Risk": "🚨"}
LEVEL_TEXT = {
    "Safe": "مفيش علامات نصب واضحة، بس خليك دايمًا حذر.",
    "Suspicious": "فيه حاجات مش مريحة في الرسالة. اتأكد قبل ما تعمل أي حاجة.",
    "High Risk": "الرسالة دي غالبًا نصب. متتعاملش معاها خالص.",
}
AGENT_NAMES = {
    "message": "🔍 نص الرسالة",
    "url": "🔗 اللينكات",
    "sender": "👤 المرسل",
}
REPO_URL = "https://github.com/ibrahimqqq11-collab/phishguard"


def score_color(score):
    if score < 40:
        return COLORS["Safe"]
    if score < 70:
        return COLORS["Suspicious"]
    return COLORS["High Risk"]


def safe_html(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def load_samples():
    samples = {}
    for file_name in sorted(os.listdir("samples")):
        if file_name.endswith(".json"):
            with open(os.path.join("samples", file_name), encoding="utf-8") as f:
                sample = json.load(f)
            samples[sample["title"]] = sample
    return samples


SAMPLES = load_samples()

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())


def put_sample_in_boxes():
    sample = SAMPLES[st.session_state.sample_choice]
    st.session_state.text = sample["text"]
    st.session_state.sender = sample["sender"]


def clear_boxes():
    st.session_state.text = ""
    st.session_state.sender = ""
    st.session_state.pop("last_result", None)


def make_text_report(text, sender, result):
    final = result["final"]
    lines = [
        "PhishGuard - تقرير تحليل رسالة",
        "=" * 40,
        "النتيجة: " + final["level_ar"] + " (" + final["level"] + ")",
        "درجة الخطر: " + str(final["score"]) + " من 100",
        "",
        "الرسالة:",
        text,
        "",
        "المرسل: " + (sender or "-"),
        "",
        "الشرح:",
        final["explanation"],
        "",
        "الأسباب:",
    ]
    for reason in final["top_reasons"]:
        lines.append("- " + reason)
    lines.append("")
    lines.append("النصيحة:")
    for tip in final["advice"]:
        lines.append("- " + tip)
    lines.append("")
    lines.append("تفاصيل الـ agents:")
    for name, title in AGENT_NAMES.items():
        part = result.get(name + "_result")
        if part is None or part["score"] is None:
            lines.append(title + ": مش داخل في الحساب")
        else:
            lines.append(title + ": " + str(part["score"]) + "/100")
    return "\n".join(lines)


def show_result_card(final):
    color = COLORS[final["level"]]
    st.markdown(
        '<div class="result-card" style="border-color:' + color + '55">'
        '<div class="gauge" style="background: conic-gradient(' + color + " " + str(final["score"]) +
        '%, #e6e9ef 0)"><div class="gauge-inner"><div class="gauge-score" style="color:' + color + '">' +
        str(final["score"]) + '</div><div class="gauge-max">من 100</div></div></div>'
        '<div><p class="level-title" style="color:' + color + '">' + ICONS[final["level"]] + " " +
        final["level_ar"] + ' <span style="font-size:1rem;color:#90a4ae">(' + final["level"] + ")</span></p>"
        '<p class="level-sub">' + LEVEL_TEXT[final["level"]] + "</p></div></div>",
        unsafe_allow_html=True,
    )


def show_agent_cards(result):
    final = result["final"]
    columns = st.columns(3)
    index = 0
    for name, title in AGENT_NAMES.items():
        part = result.get(name + "_result")
        if part is None:
            body = '<div class="agent-score" style="color:#b0bec5">—</div>' \
                   '<div class="agent-meta">اتخطى: مفيش لينكات</div>'
        elif part["score"] is None:
            body = '<div class="agent-score" style="color:#b0bec5">—</div>' \
                   '<div class="agent-meta">مفيش مرسل، مش داخل في الحساب</div>'
        else:
            color = score_color(part["score"])
            weight = round(final["weights"][name] * 100)
            body = ('<div class="agent-score" style="color:' + color + '">' + str(part["score"]) +
                    '<span style="font-size:.9rem;color:#90a4ae">/100</span></div>'
                    '<div class="bar"><div class="bar-fill" style="width:' + str(part["score"]) +
                    "%;background:" + color + '"></div></div>'
                    '<div class="agent-meta">الوزن في القرار: ' + str(weight) + "%</div>")
        columns[index].markdown('<div class="agent-card"><div class="agent-name">' + title + "</div>" + body +
                                "</div>", unsafe_allow_html=True)
        index = index + 1


def show_report(text, sender, result):
    final = result["final"]
    show_result_card(final)

    if final["llm_error"]:
        st.warning("Gemini مش متاح دلوقتي، فالشرح طالع من القواعد بس. الدرجة نفسها اتحسبت عادي.")
        st.caption("السبب: " + final["llm_error"][:150])
    elif result["message_result"].get("error"):
        st.caption("ℹ️ Gemini ماردش على فحص نص الرسالة، فالـ agent ده اشتغل بالقواعد بس.")

    st.markdown('<div class="section-title">💬 الخلاصة</div>', unsafe_allow_html=True)
    st.write(final["explanation"])

    st.markdown('<div class="section-title">🧾 الأسباب</div>', unsafe_allow_html=True)
    css_class = "reason safe" if final["level"] == "Safe" else "reason"
    for reason in final["top_reasons"]:
        st.markdown('<div class="' + css_class + '">' + safe_html(reason) + "</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-title">🛡️ تعمل إيه؟</div>', unsafe_allow_html=True)
    for tip in final["advice"]:
        st.markdown('<div class="tip">' + safe_html(tip) + "</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-title">🤖 رأي كل agent</div>', unsafe_allow_html=True)
    show_agent_cards(result)

    for name, title in AGENT_NAMES.items():
        part = result.get(name + "_result")
        if part is None or part["score"] is None:
            continue
        with st.expander("تفاصيل " + title):
            for reason in part["reasons"]:
                st.markdown("- " + reason)
            for link in part.get("links", []):
                st.code(link["url"] + "  →  " + str(link["score"]) + "/100", language=None)
            st.caption("الطريقة: " + part["method"])

    st.download_button("⬇️ نزّل التقرير", make_text_report(text, sender, result), file_name="phishguard_report.txt",
                       mime="text/plain", use_container_width=True)


def check_tab():
    if not get_gemini():
        st.info("شغال بالقواعد بس (مفيش مفتاح Gemini). التحليل شغال عادي، بس الشرح هيبقى أبسط وقراءة "
                "السكرينشوت مش متاحة.")

    col1, col2 = st.columns([3, 1])
    col1.selectbox("أمثلة جاهزة", list(SAMPLES), key="sample_choice", label_visibility="collapsed")
    col2.button("✨ جرّب مثال", on_click=put_sample_in_boxes, use_container_width=True)

    st.text_area("نص الرسالة", key="text", height=150, placeholder="الصق رسالة SMS أو واتساب أو إيميل هنا...")
    st.text_input("المرسل (اختياري)", key="sender",
                  placeholder="رقم أو اسم أو إيميل، مثال: 01012345678 أو Vodafone أو support@gmail.com")
    image = st.file_uploader("أو ارفع سكرينشوت للرسالة", type=["png", "jpg", "jpeg", "webp"])

    col1, col2 = st.columns([3, 1])
    analyze_clicked = col1.button("🔍 حلّل", type="primary", use_container_width=True)
    col2.button("مسح", on_click=clear_boxes, use_container_width=True)

    if analyze_clicked:
        text = st.session_state.text
        sender = st.session_state.sender
        if image is not None:
            if not get_gemini():
                st.error("قراءة السكرينشوت محتاجة مفتاح Gemini. الصق النص بدلها.")
                return
            try:
                with st.spinner("بقرا السكرينشوت..."):
                    extracted = read_screenshot(image.getvalue(), image.type)
            except Exception:
                st.error("معرفتش أقرا الصورة دلوقتي (ممكن Gemini واقف أو وصلنا للحد المجاني). جرّب تاني أو "
                         "الصق النص.")
                return
            if str(extracted.get("text", "")).strip() == "":
                st.error("معرفتش ألاقي نص رسالة في الصورة. جرّب صورة أوضح أو الصق النص.")
                return
            text = (text + "\n" + str(extracted.get("text", ""))).strip()
            if sender == "":
                sender = str(extracted.get("sender", ""))
            st.caption("النص اللي اتقرا من الصورة: " + str(extracted.get("text", ""))[:300])

        if text.strip() == "":
            st.warning("اكتب أو الصق رسالة الأول.")
            return

        with st.spinner("الـ agents بيحللوا الرسالة..."):
            result = analyze(text, sender)
        save_analysis(text, sender, result, st.session_state.session_id)
        st.session_state.last_result = {"text": text, "sender": sender, "result": result}

    if "last_result" in st.session_state:
        last = st.session_state.last_result
        show_report(last["text"], last["sender"], last["result"])


def history_tab():
    history = load_history(20, st.session_state.session_id)
    if len(history) == 0:
        st.caption("لسه محللتش أي رسالة في الجلسة دي.")
        return
    st.caption("آخر التحليلات بتاعتك في الجلسة دي (أرقام الكروت والحسابات متخبية).")
    for item in history:
        st.markdown(
            '<div class="history-row"><span class="pill" style="background:' + COLORS[item["level"]] + '">' +
            str(item["score"]) + "</span><span>" + safe_html(item["text"][:90]) + '</span>'
            '<span class="muted" style="margin-right:auto">' + item["created_at"] + "</span></div>",
            unsafe_allow_html=True,
        )
    if st.button("🗑️ امسح السجل بتاعي"):
        clear_history(st.session_state.session_id)
        st.rerun()


def stats_tab():
    counts = count_by_level()
    total = counts["Safe"] + counts["Suspicious"] + counts["High Risk"]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("كل التحليلات", total)
    col2.metric("✅ آمنة", counts["Safe"])
    col3.metric("⚠️ مشبوهة", counts["Suspicious"])
    col4.metric("🚨 خطر عالي", counts["High Risk"])
    if total > 0:
        names = {"Safe": "✅ آمنة", "Suspicious": "⚠️ مشبوهة", "High Risk": "🚨 خطر عالي"}
        for level in ["High Risk", "Suspicious", "Safe"]:
            percent = round(counts[level] / total * 100)
            st.markdown(
                '<div style="direction:rtl;margin:6px 0"><div style="display:flex;justify-content:space-between">'
                "<span>" + names[level] + '</span><span class="muted">' + str(percent) + "%</span></div>"
                '<div class="bar"><div class="bar-fill" style="width:' + str(percent) + "%;background:" +
                COLORS[level] + '"></div></div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-title">📊 نتايج الاختبار</div>', unsafe_allow_html=True)
    st.markdown(
        "| مجموعة الاختبار | الدقة | النصب اللي اتمسك | رسايل سليمة اتقال عليها نصب |\n"
        "|---|---|---|---|\n"
        "| الأساسية (40 رسالة) | 100% | 20/20 | 0 |\n"
        "| رسايل جديدة محدش شافها (20 رسالة) | 85% | 7/10 | 0 |"
    )
    st.caption("المجموعة التانية اتكتبت بعد ما القواعد خلصت عشان نقيس الأداء الحقيقي. الأرقام دي بالقواعد بس من "
               "غير Gemini.")


def about_tab():
    st.markdown("""
**PhishGuard** مشروع طلبة بيكشف رسايل النصب (SMS، واتساب، إيميل) بالعربي والإنجليزي، ومعمول للمستخدم المصري.

#### إزاي بيشتغل؟
الرسالة بتروح لـ 3 agents في نفس الوقت، وبعدين الـ Decision Agent بيجمع رأيهم:

| Agent | بيعمل إيه | الوزن |
|---|---|---|
| 🔍 نص الرسالة | بيدور على علامات النصب: استعجال، تهديد، جوايز، طلب OTP أو فلوس، انتحال شخصية | 35% |
| 🔗 اللينكات | بيفحص اللينك **من غير ما يفتحه**: IP، روابط مختصرة، دومين شبه دومين شركة معروفة | 40% |
| 👤 المرسل | بيقارن اسم الشركة اللي في الرسالة برقم أو إيميل المرسل | 25% |
| ⚖️ القرار | بيحسب الدرجة النهائية، وGemini بيكتب الشرح والنصيحة بالعامية | — |

لو مفيش لينك أو مفيش مرسل، الأوزان بتتوزع على الباقيين.

#### الدرجات
- **0 – 39** ✅ آمنة
- **40 – 69** ⚠️ مشبوهة
- **70 – 100** 🚨 خطر عالي

#### الأمان والخصوصية
- نص الرسالة بيتعامل على إنه **بيانات** مش أوامر، ولو الرسالة حاولت توجّه الذكاء الاصطناعي (زي "ignore previous instructions") ده بيتحسب علامة نصب.
- أرقام الكروت والحسابات بتتخبى قبل الحفظ.
- السجل بيظهر لك إنت بس في الجلسة بتاعتك.
- مفتاح Gemini محفوظ في Streamlit Secrets ومش موجود في الكود.

> PhishGuard أداة للتوعية ومش بتضمن 100%. لو شاكك في رسالة، كلّم الجهة من رقمها الرسمي.
""")
    st.link_button("الكود على GitHub", REPO_URL, use_container_width=True)


st.markdown(
    '<div class="hero"><h1>🛡️ PhishGuard</h1>'
    "<p>الصق أي رسالة جاتلك، وفي ثواني هتعرف إذا كانت نصب ولا لأ ... وليه.</p>"
    '<span class="badge"><bdi>🤖 4 agents</bdi></span><span class="badge">🔗 اللينكات مش بتتفتح</span>'
    '<span class="badge">🔒 بياناتك متخبية</span><span class="badge">🇪🇬 عربي وإنجليزي</span></div>',
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4 = st.tabs(["🔍 افحص رسالة", "📜 السجل", "📊 الإحصائيات", "ℹ️ عن المشروع"])
with tab1:
    check_tab()
with tab2:
    history_tab()
with tab3:
    stats_tab()
with tab4:
    about_tab()

st.markdown('<div class="footer">PhishGuard · مشروع طلبة · Python + Streamlit + LangGraph + Gemini</div>',
            unsafe_allow_html=True)
