import json
import os

import streamlit as st

if os.path.exists(".env"):
    with open(".env", encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"'))

from agents import get_gemini, read_screenshot
from database import clear_history, load_history, save_analysis
from graph import analyze

st.set_page_config(page_title="PhishGuard", page_icon="🛡️", layout="centered")

st.markdown("""
<style>
  .stApp, .stMarkdown, .stTextArea textarea, .stTextInput input, label, p, li, h1, h2, h3 {
      direction: rtl; text-align: right; font-family: 'Segoe UI', Tahoma, sans-serif; }
  .risk-box { padding: 18px; border-radius: 12px; color: white; text-align: center; margin: 10px 0; }
  .risk-box h2 { margin: 0; text-align: center; color: white; }
  .risk-box p { margin: 4px 0 0; text-align: center; font-size: 1.1rem; }
  code { direction: ltr; }
</style>
""", unsafe_allow_html=True)

COLORS = {"Safe": "#2e7d32", "Suspicious": "#f9a825", "High Risk": "#c62828"}
ICONS = {"Safe": "✅", "Suspicious": "⚠️", "High Risk": "🚨"}
AGENT_NAMES = {
    "message": "🔍 Message Agent (نص الرسالة)",
    "url": "🔗 URL Agent (اللينكات)",
    "sender": "👤 Sender Agent (المرسل)",
}


def load_samples():
    samples = {}
    for file_name in sorted(os.listdir("samples")):
        if file_name.endswith(".json"):
            with open(os.path.join("samples", file_name), encoding="utf-8") as f:
                sample = json.load(f)
            samples[sample["title"]] = sample
    return samples


SAMPLES = load_samples()


def put_sample_in_boxes():
    sample = SAMPLES[st.session_state.sample_choice]
    st.session_state.text = sample["text"]
    st.session_state.sender = sample["sender"]


def show_report(result):
    final = result["final"]
    color = COLORS[final["level"]]
    icon = ICONS[final["level"]]

    st.markdown(
        '<div class="risk-box" style="background:' + color + '">'
        "<h2>" + icon + " " + final["level_ar"] + " (" + final["level"] + ")</h2>"
        "<p>درجة الخطر: " + str(final["score"]) + " من 100</p></div>",
        unsafe_allow_html=True,
    )
    st.progress(final["score"] / 100)

    error = final["llm_error"] or result["message_result"].get("error")
    if error:
        st.warning("Gemini مش متاح دلوقتي، فالنتيجة طالعة من القواعد بس (الدرجة نفسها مش بتتأثر).")
        st.caption("السبب: " + error[:150])

    st.subheader("ليه؟")
    st.write(final["explanation"])
    for reason in final["top_reasons"]:
        st.markdown("- " + reason)

    st.subheader("نصيحتنا")
    for tip in final["advice"]:
        st.markdown("- " + tip)

    st.subheader("تفاصيل كل agent")
    for name, title in AGENT_NAMES.items():
        part = result.get(name + "_result")
        if part is None:
            st.caption(title + ": اتخطى (مفيش لينكات في الرسالة)")
            continue

        if part["score"] is None:
            label = title + ": — · مش داخل في الحساب"
        else:
            weight = round(final["weights"][name] * 100)
            label = title + ": " + str(part["score"]) + "/100 · الوزن " + str(weight) + "%"

        with st.expander(label):
            for reason in part["reasons"]:
                st.markdown("- " + reason)
            for link in part.get("links", []):
                st.code(link["url"] + "  →  " + str(link["score"]) + "/100", language=None)
            st.caption("الطريقة: " + part["method"])


st.title("🛡️ PhishGuard")
st.write("الصق رسالة SMS أو واتساب أو إيميل، أو ارفع سكرينشوت، و4 agents هيقولولك لو فيها نصب.")
if not get_gemini():
    st.info("شغال بالقواعد بس (مفيش مفتاح Gemini). التحليل شغال عادي، بس الشرح هيبقى أبسط وقراءة السكرينشوت مش متاحة.")

col1, col2 = st.columns([3, 1])
col1.selectbox("أمثلة جاهزة", list(SAMPLES), key="sample_choice", label_visibility="collapsed")
col2.button("جرّب مثال", on_click=put_sample_in_boxes, use_container_width=True)

text = st.text_area("نص الرسالة", key="text", height=150, placeholder="الصق الرسالة هنا...")
sender = st.text_input("المرسل (اختياري): اسم أو رقم أو إيميل", key="sender",
                       placeholder="مثال: 01012345678 أو Vodafone أو support@gmail.com")
image = st.file_uploader("أو ارفع سكرينشوت للرسالة", type=["png", "jpg", "jpeg", "webp"])

if st.button("حلّل", type="primary", use_container_width=True):
    if image is not None:
        if not get_gemini():
            st.error("قراءة السكرينشوت محتاجة مفتاح Gemini. الصق النص بدلها.")
            st.stop()
        try:
            with st.spinner("بقرا السكرينشوت..."):
                extracted = read_screenshot(image.getvalue(), image.type)
        except Exception:
            st.error("معرفتش أقرا الصورة دلوقتي (ممكن Gemini واقف أو وصلنا للحد المجاني). جرّب تاني أو الصق النص.")
            st.stop()
        text = (text + "\n" + extracted.get("text", "")).strip()
        if sender == "":
            sender = extracted.get("sender", "")
        st.caption("النص اللي اتقرا من الصورة: " + extracted.get("text", "")[:300])

    if text.strip() == "":
        st.warning("اكتب أو الصق رسالة الأول.")
        st.stop()

    with st.spinner("الـ agents بيحللوا الرسالة..."):
        result = analyze(text, sender)
    save_analysis(text, sender, result)
    show_report(result)

st.divider()
with st.expander("📜 التحليلات السابقة (History)"):
    history = load_history()
    if len(history) == 0:
        st.caption("لسه مفيش تحليلات.")
    for item in history:
        st.markdown(ICONS[item["level"]] + " **" + str(item["score"]) + "/100** · " +
                    item["created_at"] + " · " + item["text"][:80])
    if len(history) > 0 and st.button("امسح السجل"):
        clear_history()
        st.rerun()

st.caption("أرقام الكروت والحسابات بتتخبى قبل الحفظ. اللينكات بتتفحص من غير ما تتفتح.")
