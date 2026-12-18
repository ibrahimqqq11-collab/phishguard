import json
import os
import time
import urllib.parse
import uuid

import streamlit as st

if os.path.exists(".env"):
    with open(".env", encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"'))

import hmac

from agents import get_gemini, get_secret, read_screenshot
from database import (clear_history, count_by_level, count_feedback, count_wrong, load_evaluations, load_history,
                      save_analysis, save_evaluation, save_feedback)
from gmail_watch import check_inbox, clean_login, get_status, set_paused
from graph import analyze
from report import make_pdf_report
from texts import UI, translate_reason
from tools import find_marks

st.set_page_config(page_title="PhishGuard", page_icon="🛡️", layout="centered")

CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
  :root { --bg: {{bg}}; --card: {{card}}; --soft: {{soft}}; --text: {{text}}; --muted: {{muted}};
          --border: {{border}}; --title: {{title}}; --primary: {{primary}}; --primary-hover: {{primary_hover}};
          --warn-bg: {{warn_bg}}; --warn-text: {{warn_text}}; --ok-bg: {{ok_bg}}; --ok-text: {{ok_text}};
          --tip-bg: {{tip_bg}}; --tip-text: {{tip_text}}; }
  html, body, .stApp, .stMarkdown, .stTextArea textarea, .stTextInput input, label, p, li,
  h1, h2, h3, h4, button, .stTabs, .stExpander, .stAlert, .stCaption {
      font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif !important; }
  .stApp, .stMarkdown, .stTextArea textarea, .stTextInput input, label, p, li, h1, h2, h3, h4,
  .stTabs [data-baseweb="tab-list"], .stAlert, .stExpander { direction: {{DIR}}; text-align: {{ALIGN}}; }
  #MainMenu, footer { visibility: hidden; }
  header[data-testid="stHeader"] { background: transparent; }
  .stApp { background-color: var(--bg); background-image: url("{{BG}}"); background-size: cover;
           background-position: center; background-attachment: fixed; color: var(--text); }
  .stApp p, .stApp li, .stApp label, .stApp span, .stApp td, .stApp th, .stApp summary,
  [data-testid="stMetricValue"], [data-testid="stMetricLabel"] { color: var(--text); }
  [data-testid="stCaptionContainer"], .stCaption, small { color: var(--muted) !important; }
  .block-container { max-width: 820px; margin-top: 2.2rem; margin-bottom: 2.5rem; padding: 2rem 2.2rem 2.4rem;
                     background: var(--card); border-radius: 22px; border: 1px solid var(--border);
                     box-shadow: 0 18px 50px rgba(0, 0, 0, .12); transition: background .3s; }
  .stTextArea textarea, .stTextInput input, [data-baseweb="select"] > div, [data-testid="stFileUploaderDropzone"] {
      background: var(--soft) !important; color: var(--text) !important; border-color: var(--border) !important;
      border-radius: 12px; }
  [data-baseweb="textarea"], [data-baseweb="input"], [data-baseweb="base-input"] {
      background: var(--soft) !important; border-color: var(--border) !important; }
  .stTextArea textarea::placeholder, .stTextInput input::placeholder { color: var(--muted) !important; }
  [data-baseweb="popover"] li { background: var(--card); color: var(--text); }
  .stButton button, .stDownloadButton button, [data-testid="stLinkButton"] a, .stLinkButton a {
      background: var(--soft) !important; color: var(--text) !important; border-color: var(--border) !important; }
  [data-testid="stLinkButton"] a p, .stLinkButton a p, .stDownloadButton button p { color: var(--text) !important; }
  [data-testid="stLinkButton"] a:hover, .stButton button:hover, .stDownloadButton button:hover {
      border-color: var(--primary) !important; }
  .chart { display: flex; gap: 14px; align-items: flex-end; height: 170px; padding: 10px 4px; direction: ltr;
           border-bottom: 1px solid var(--border); margin-bottom: 8px; }
  .chart-day { display: flex; flex-direction: column; align-items: center; gap: 6px; flex: 1; max-width: 70px; }
  .chart-bar { width: 100%; display: flex; flex-direction: column; border-radius: 8px 8px 0 0; overflow: hidden;
               animation: rise .6s ease-out; }
  blockquote { border-color: var(--border) !important; color: var(--muted); }
  input:-webkit-autofill, input:-webkit-autofill:hover, input:-webkit-autofill:focus {
      -webkit-box-shadow: 0 0 0 1000px var(--soft) inset !important; -webkit-text-fill-color: var(--text) !important;
      caret-color: var(--text); }
  [data-testid="stTextInputRootElement"], [data-testid="stTextInputRootElement"] > div,
  [data-baseweb="input"] > div { background: var(--soft) !important; }
  [data-baseweb="input"] button, [data-testid="stTextInputRootElement"] button {
      background: var(--soft) !important; color: var(--muted) !important; }
  [data-baseweb="select"] svg { color: var(--text) !important; fill: var(--text) !important; }
  [data-testid="stExpander"] details[open] > summary, details summary:focus { background: var(--soft) !important; }
  .stButton button[kind="primary"] { background: var(--primary) !important; border-color: var(--primary) !important;
                                     color: #ffffff !important; font-weight: 700; }
  .stButton button[kind="primary"]:hover { background: var(--primary-hover) !important;
                                           border-color: var(--primary-hover) !important; }
  [data-testid="stExpander"] details { background: var(--soft); border-color: var(--border); }
  [data-testid="stExpander"] summary, [data-testid="stExpander"] summary:hover {
      background: var(--soft) !important; color: var(--text) !important; }
  [data-testid="stExpander"] summary p, [data-testid="stExpander"] summary svg { color: var(--title) !important;
                                                                                 fill: var(--title); }
  [data-testid="stExpanderDetails"] { background: var(--card); }
  [data-testid="stCode"], [data-testid="stCode"] pre, .stCode pre, .stCodeBlock pre {
      background: var(--soft) !important; border: 1px solid var(--border); border-radius: 10px; }
  [data-testid="stCode"] code, [data-testid="stCode"] span, .stCode code, .stCodeBlock code {
      color: var(--text) !important; background: transparent !important; }
  [data-testid="stCode"] button { background: var(--card) !important; color: var(--text) !important; }
  [data-testid="stAlert"], [data-testid="stAlertContainer"], .stAlert > div { background: var(--tip-bg) !important; }
  [data-testid="stAlert"] p, [data-testid="stAlertContainer"] p { color: var(--tip-text) !important; }
  .stSelectbox [role="group"], .stSelectbox input, .stSelectbox [data-baseweb="select"] > div {
      background-color: var(--soft) !important; color: var(--text) !important; border-color: var(--border) !important; }
  [role="listbox"], [role="option"] { background-color: var(--card) !important; color: var(--text) !important; }
  .stButton button[kind="primary"] p { color: #ffffff !important; }
  [data-testid="stFileUploaderDropzone"] button { background: var(--card) !important; color: var(--text) !important;
                                                  border-color: var(--border) !important; }
  .stMarkdown table th, .stMarkdown table td { border-color: var(--border); }
  .stMarkdown table th { background: var(--soft); }
  a { color: var(--primary); }
  .top { display: flex; align-items: center; gap: 16px; direction: {{DIR}}; margin: 4px 0 18px; }
  .logo { width: 56px; min-width: 56px; height: 56px; border-radius: 16px; background: var(--primary);
          display: flex; align-items: center; justify-content: center; }
  .top h1 { color: var(--title); margin: 0; padding: 0; font-size: 2rem; font-weight: 800; line-height: 1.2; }
  .top p { color: var(--muted); margin: 2px 0 0; font-size: 1rem; }
  .stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid var(--border); }
  .stTabs [data-baseweb="tab"] { font-weight: 700; padding: 8px 12px; }
  .stTabs [data-baseweb="tab"] p { color: var(--muted); }
  .stTabs [aria-selected="true"] p { color: var(--title); }
  .stTabs [data-baseweb="tab-highlight"] { background-color: var(--title); }
  .stTabs [data-baseweb="tab-border"] { background-color: var(--border); }
  .result-card { border-radius: 18px; padding: 22px; margin: 16px 0; display: flex; gap: 22px;
                 align-items: center; direction: {{DIR}}; border: 1px solid var(--border); background: var(--card);
                 animation: rise .45s ease-out; }
  @keyframes rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
  .gauge { width: 132px; min-width: 132px; height: 132px; border-radius: 50%; display: flex;
           align-items: center; justify-content: center; }
  .gauge-inner { width: 104px; height: 104px; border-radius: 50%; background: var(--card); display: flex;
                 flex-direction: column; align-items: center; justify-content: center; }
  .gauge-score { font-size: 2.1rem; font-weight: 800; line-height: 1; }
  .gauge-max { font-size: .8rem; color: var(--muted); }
  .level-title { font-size: 1.55rem; font-weight: 800; margin: 0 0 4px; }
  .level-sub { color: var(--muted); margin: 0; font-size: .98rem; line-height: 1.7; }
  .agent-card { border: 1px solid var(--border); border-radius: 14px; padding: 14px; background: var(--soft);
                direction: {{DIR}}; text-align: {{ALIGN}}; min-height: 128px; }
  .agent-name { font-weight: 700; font-size: .95rem; margin-bottom: 6px; color: var(--title); }
  .agent-score { font-size: 1.5rem; font-weight: 800; }
  .agent-meta { color: var(--muted); font-size: .8rem; }
  .bar { height: 7px; border-radius: 99px; background: var(--border); margin: 8px 0 6px; overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 99px; animation: grow .8s ease-out; transform-origin: {{ALIGN}}; }
  @keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
  .reason { background: var(--warn-bg); border-radius: 10px; padding: 9px 14px; margin: 6px 0;
            direction: {{DIR}}; text-align: {{ALIGN}}; color: var(--warn-text); }
  .reason.safe { background: var(--ok-bg); color: var(--ok-text); }
  .tip { background: var(--tip-bg); border-radius: 10px; padding: 9px 14px; margin: 6px 0; direction: {{DIR}};
         text-align: {{ALIGN}}; color: var(--tip-text); }
  .section-title { font-weight: 800; font-size: 1.1rem; margin: 20px 0 6px; color: var(--title);
                   direction: {{DIR}}; text-align: {{ALIGN}}; }
  .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-inline-end: 8px; }
  .history-row { display: flex; gap: 10px; align-items: center; border-bottom: 1px solid var(--border);
                 padding: 9px 2px; direction: {{DIR}}; }
  .pill { border-radius: 999px; color: white; padding: 2px 10px; font-size: .8rem; font-weight: 700;
          white-space: nowrap; }
  .muted { color: var(--muted); font-size: .82rem; white-space: nowrap; }
  code { direction: ltr; }
  @property --p { syntax: '<number>'; inherits: false; initial-value: 0; }
  @property --n { syntax: '<integer>'; inherits: false; initial-value: 0; }
  .gauge { animation: fill 1.2s ease-out forwards; }
  @keyframes fill { from { --p: 0; } to { --p: var(--target); } }
  .gauge-score::after { content: counter(n); counter-reset: n var(--n); animation: count 1.2s ease-out forwards; }
  @keyframes count { from { --n: 0; } to { --n: var(--target); } }
  .agent-card.pop { opacity: 0; animation: rise .5s ease-out forwards; }
  .agent-head { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
  .agent-icon { width: 34px; height: 34px; min-width: 34px; border-radius: 10px; display: flex;
                align-items: center; justify-content: center; }
  .agent-tag { border-radius: 999px; padding: 1px 9px; font-size: .75rem; font-weight: 700; color: #ffffff; }
  .marked { background: var(--soft); border: 1px solid var(--border); border-radius: 14px; padding: 14px 16px;
            line-height: 2.1; direction: {{DIR}}; text-align: {{ALIGN}}; white-space: pre-wrap; word-break: break-word; }
  .marked mark { background: #ffe0b2; color: #6d3b00; border-radius: 6px; padding: 1px 4px; }
  .marked mark.link { background: #ffcdd2; color: #8e0000; direction: ltr; unicode-bidi: embed; }
  .logo { background: linear-gradient(135deg, #0e2a47, #3d7bc4); box-shadow: 0 8px 20px rgba(14, 42, 71, .25); }
  .logo svg { animation: beat 3s ease-in-out infinite; }
  @keyframes beat { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.08); } }
  @media (max-width: 640px) { .result-card { flex-direction: column; text-align: center; }
                              .block-container { margin-top: 0; border-radius: 0; padding: 1.2rem; }
                              .top h1 { font-size: 1.6rem; } .top p { font-size: .9rem; }
                              .stTabs [data-baseweb="tab-list"] { overflow-x: auto; flex-wrap: nowrap; }
                              .stTabs [data-baseweb="tab"] { padding: 6px 8px; white-space: nowrap; }
                              .agent-card { min-height: 0; margin-bottom: 8px; }
                              .gauge { width: 118px; min-width: 118px; height: 118px; } }
</style>
"""

THEMES = {
    "light": {"bg": "#eef2f7", "card": "#ffffff", "soft": "#f6f8fb", "text": "#14202e", "muted": "#5b6b7d",
              "border": "#e3e8ef", "title": "#0e2a47", "primary": "#0e2a47", "primary_hover": "#17406b",
              "warn_bg": "#fdf3e7", "warn_text": "#5a3a1a", "ok_bg": "#e9f6ee", "ok_text": "#1d5b36",
              "tip_bg": "#eef4fb", "tip_text": "#0e2a47", "line": "#c9d4e2", "node": "#ffffff"},
    "dark": {"bg": "#0a1320", "card": "#111d2c", "soft": "#172638", "text": "#e3eaf3", "muted": "#93a3b5",
             "border": "#24364c", "title": "#f1f5fa", "primary": "#3d7bc4", "primary_hover": "#5590d6",
             "warn_bg": "#3a2b19", "warn_text": "#f6dcb8", "ok_bg": "#15352a", "ok_text": "#bfe8cf",
             "tip_bg": "#142a42", "tip_text": "#d3e5fa", "line": "#22364d", "node": "#111d2c"},
}

LOGO = ('<svg width="30" height="30" viewBox="0 0 24 24" fill="none">'
        '<path d="M12 2 4 5v6c0 5 3.4 9.4 8 11 4.6-1.6 8-6 8-11V5l-8-3z" fill="#ffffff"/>'
        '<path d="m8.5 12 2.5 2.5 4.5-5" stroke="#0e2a47" stroke-width="2" fill="none" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def make_background(theme):
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">'
    for x in range(40, 1600, 80):
        for y in range(40, 900, 80):
            svg = svg + '<circle cx="' + str(x) + '" cy="' + str(y) + '" r="1.6" fill="' + theme["line"] + '"/>'
    lanes = [220, 450, 680]
    colors = ["#3d7bc4", "#d64545", "#e9a23b"]
    for i in range(3):
        y = lanes[i]
        left = "M -20 " + str(450 + (i - 1) * 60) + " C 120 " + str(450 + (i - 1) * 60) + " 180 " + str(y) + " 330 " + str(y)
        right = "M 1270 " + str(y) + " C 1380 " + str(y) + " 1400 450 1470 450"
        svg = svg + '<path d="' + left + '" stroke="' + theme["line"] + '" stroke-width="2" fill="none"/>'
        svg = svg + '<path d="' + right + '" stroke="' + theme["line"] + '" stroke-width="2" fill="none"/>'
        svg = svg + '<circle cx="330" cy="' + str(y) + '" r="16" fill="' + theme["node"] + '" stroke="' + colors[i] + '" stroke-width="3"/>'
        svg = svg + '<circle cx="1270" cy="' + str(y) + '" r="16" fill="' + theme["node"] + '" stroke="' + colors[i] + '" stroke-width="3"/>'
        for k in range(2):
            begin = str(i * 1.3 + k * 3) + "s"
            svg = svg + ('<circle r="6" fill="' + colors[i] + '"><animateMotion dur="6s" repeatCount="indefinite" begin="' +
                         begin + '" path="' + left + '"/><animate attributeName="opacity" values="0;1;1;0" dur="6s" repeatCount="indefinite" begin="' + begin + '"/></circle>')
            svg = svg + ('<circle r="6" fill="' + colors[i] + '"><animateMotion dur="6s" repeatCount="indefinite" begin="' +
                         begin + '" path="' + right + '"/><animate attributeName="opacity" values="0;1;1;0" dur="6s" repeatCount="indefinite" begin="' + begin + '"/></circle>')
    svg = svg + '<path d="M 1470 450 L 1620 450" stroke="' + theme["line"] + '" stroke-width="2"/>'
    svg = svg + '<circle cx="1470" cy="450" r="22" fill="' + theme["node"] + '" stroke="#2e9e6a" stroke-width="3"/>'
    svg = svg + '<circle cx="1470" cy="450" r="22" fill="none" stroke="#2e9e6a" stroke-width="2">'
    svg = svg + '<animate attributeName="r" values="22;40" dur="3s" repeatCount="indefinite"/>'
    svg = svg + '<animate attributeName="opacity" values="0.6;0" dur="3s" repeatCount="indefinite"/></circle>'
    svg = svg + "</svg>"
    return "data:image/svg+xml," + urllib.parse.quote(svg)


def dot(color):
    return '<span class="dot" style="background:' + color + '"></span>'


COLORS = {"Safe": "#2e7d32", "Suspicious": "#ef8f00", "High Risk": "#c62828"}
REPO_URL = "https://github.com/ibrahimqqq11-collab/phishguard"
TEST_FILES = {
    "tests/test_set.json (40)": "tests/test_set.json",
    "tests/holdout_set.json (20)": "tests/holdout_set.json",
    "tests/holdout_set_2.json (30)": "tests/holdout_set_2.json",
}

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "lang_choice" not in st.session_state:
    st.session_state.lang_choice = "العربية"
if "theme_choice" not in st.session_state:
    st.session_state.theme_choice = "Light"

def theme_name(value):
    if st.session_state.lang_choice == "English":
        return value
    if value == "Light":
        return "فاتح"
    return "غامق"


theme_column, space, language_column = st.columns([1, 2, 1])
theme_column.radio("Theme", ["Light", "Dark"], key="theme_choice", format_func=theme_name, horizontal=True,
                   label_visibility="collapsed")
language_column.radio("Language", ["العربية", "English"], key="lang_choice", horizontal=True,
                      label_visibility="collapsed")
LANG = "ar"
if st.session_state.lang_choice == "English":
    LANG = "en"
T = UI[LANG]

THEME = THEMES["light"]
if st.session_state.theme_choice == "Dark":
    THEME = THEMES["dark"]
css = CSS.replace("{{DIR}}", T["dir"]).replace("{{ALIGN}}", T["align"]).replace("{{BG}}", make_background(THEME))
for key, value in THEME.items():
    css = css.replace("{{" + key + "}}", value)
st.markdown(css, unsafe_allow_html=True)


def score_color(score):
    if score < 40:
        return COLORS["Safe"]
    if score < 70:
        return COLORS["Suspicious"]
    return COLORS["High Risk"]


def safe_html(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tr(text):
    return translate_reason(text, LANG)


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


def clear_boxes():
    st.session_state.text = ""
    st.session_state.sender = ""
    st.session_state.pop("last_result", None)


def show_result_card(final):
    color = COLORS[final["level"]]
    english_label = ""
    if LANG == "ar":
        english_label = ' <span style="font-size:1rem;color:#90a4ae">(' + final["level"] + ")</span>"
    st.markdown(
        '<div class="result-card" style="border-color:' + color + '55">'
        '<div class="gauge" style="--target:' + str(final["score"]) + ';background: conic-gradient(' + color +
        ' calc(var(--p) * 1%), ' + THEME["border"] + ' 0)"><div class="gauge-inner"><div class="gauge-score" style="color:' +
        color + ';--target:' + str(final["score"]) + '"></div><div class="gauge-max">' + T["of_100"] + '</div></div></div>'
        '<div><p class="level-title" style="color:' + color + '">' + T["levels"][final["level"]] + english_label + "</p>"
        '<p class="level-sub">' + T["level_text"][final["level"]] + "</p></div></div>",
        unsafe_allow_html=True,
    )


ICONS = {
    "message": '<path d="M4 5h16v11H8l-4 4z" stroke="COLOR" stroke-width="2" fill="none" stroke-linejoin="round"/>',
    "url": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" '
           'stroke="COLOR" stroke-width="2" fill="none" stroke-linecap="round"/>',
    "sender": '<circle cx="12" cy="8" r="4" stroke="COLOR" stroke-width="2" fill="none"/>'
              '<path d="M4 21c1-4 4-6 8-6s7 2 8 6" stroke="COLOR" stroke-width="2" fill="none" stroke-linecap="round"/>',
}


def agent_icon(name, color):
    svg = '<svg width="20" height="20" viewBox="0 0 24 24">' + ICONS[name].replace("COLOR", color) + "</svg>"
    return '<div class="agent-icon" style="background:' + color + '22">' + svg + "</div>"


def show_agent_cards(result):
    final = result["final"]
    columns = st.columns(3)
    index = 0
    for name, title in T["agent_names"].items():
        part = result.get(name + "_result")
        color = "#90a4ae"
        tag = ""
        if part is None:
            body = '<div class="agent-score" style="color:#b0bec5">—</div>' \
                   '<div class="agent-meta">' + T["skipped_links"] + '</div>'
        elif part["score"] is None:
            body = '<div class="agent-score" style="color:#b0bec5">—</div>' \
                   '<div class="agent-meta">' + T["skipped_sender"] + '</div>'
        else:
            color = score_color(part["score"])
            level = "Safe"
            if part["score"] >= 70:
                level = "High Risk"
            elif part["score"] >= 40:
                level = "Suspicious"
            tag = '<span class="agent-tag" style="background:' + color + '">' + T["levels"][level] + "</span>"
            weight = round(final["weights"][name] * 100)
            body = ('<div class="agent-score" style="color:' + color + '">' + str(part["score"]) +
                    '<span style="font-size:.9rem;color:#90a4ae">/100</span></div>'
                    '<div class="bar"><div class="bar-fill" style="width:' + str(part["score"]) +
                    "%;background:" + color + ";animation-delay:" + str(0.3 + index * 0.25) + 's"></div></div>'
                    '<div class="agent-meta">' + T["weight"] + str(weight) + "%</div>")
        delay = "animation-delay:" + str(index * 0.25) + "s;"
        columns[index].markdown('<div class="agent-card pop" style="' + delay + "background:" + color + '0d">'
                                '<div class="agent-head">' + agent_icon(name, color) + '<div class="agent-name" '
                                'style="margin:0">' + title + "</div>" + '<span style="margin-inline-start:auto">' +
                                tag + "</span></div>" + body + "</div>", unsafe_allow_html=True)
        index = index + 1


def marked_html(text):
    html = ""
    last = 0
    for start, end, kind in find_marks(text):
        html = html + safe_html(text[last:start])
        css_class = ""
        if kind == "link":
            css_class = ' class="link"'
        html = html + "<mark" + css_class + ">" + safe_html(text[start:end]) + "</mark>"
        last = end
    html = html + safe_html(text[last:])
    return html


def show_marks(text, final):
    if final["level"] == "Safe" or len(find_marks(text)) == 0:
        return
    st.markdown('<div class="section-title">' + T["marks_title"] + "</div>", unsafe_allow_html=True)
    st.markdown('<div class="marked">' + marked_html(text) + "</div>", unsafe_allow_html=True)
    st.caption(T["marks_note"])


def send_feedback(user_says):
    last = st.session_state.last_result
    save_feedback(last["text"], last["result"], user_says)
    st.session_state.feedback_sent = True


def show_feedback_buttons():
    if st.session_state.get("feedback_sent"):
        st.success(T["feedback_thanks"])
        return
    st.markdown('<div class="section-title">' + T["feedback_question"] + "</div>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    col1.button(T["feedback_scam"], on_click=send_feedback, args=["scam"], use_container_width=True)
    col2.button(T["feedback_safe"], on_click=send_feedback, args=["safe"], use_container_width=True)


def show_report(text, sender, result):
    final = result["final"]
    show_result_card(final)

    if final["llm_error"]:
        st.warning(T["gemini_down"])
        st.caption(T["reason_word"] + final["llm_error"][:150])
    elif result["message_result"].get("error"):
        st.caption(T["gemini_partial"])

    st.markdown('<div class="section-title">' + T["summary"] + "</div>", unsafe_allow_html=True)
    st.write(final["explanation"])
    show_marks(text, final)

    st.markdown('<div class="section-title">' + T["reasons"] + "</div>", unsafe_allow_html=True)
    css_class = "reason safe" if final["level"] == "Safe" else "reason"
    for reason in final["top_reasons"]:
        st.markdown('<div class="' + css_class + '">' + safe_html(tr(reason)) + "</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-title">' + T["advice"] + "</div>", unsafe_allow_html=True)
    for tip in final["advice"]:
        st.markdown('<div class="tip">' + safe_html(tip) + "</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-title">' + T["agents"] + "</div>", unsafe_allow_html=True)
    show_agent_cards(result)

    for name, title in T["agent_names"].items():
        part = result.get(name + "_result")
        if part is None or part["score"] is None:
            continue
        with st.expander(T["details"] + title):
            for reason in part["reasons"]:
                st.markdown("- " + tr(reason))
            for link in part.get("links", []):
                st.code(link["url"] + "  →  " + str(link["score"]) + "/100", language=None)
            st.caption(T["method"] + part["method"])

    show_feedback_buttons()
    st.download_button(T["download"], make_pdf_report(text, sender, result, LANG), file_name="phishguard_report.pdf",
                       mime="application/pdf", use_container_width=True)


def check_tab():
    if not get_gemini():
        st.info(T["no_key"])

    col1, col2 = st.columns([3, 1])
    col1.selectbox("examples", list(SAMPLES), key="sample_choice", label_visibility="collapsed")
    col2.button(T["try_example"], on_click=put_sample_in_boxes, use_container_width=True)

    st.text_area(T["message"], key="text", height=150, placeholder=T["message_hint"])
    st.text_input(T["sender"], key="sender", placeholder=T["sender_hint"])
    image = st.file_uploader(T["upload"], type=["png", "jpg", "jpeg", "webp"])
    if image is not None:
        st.image(image, caption=T["image_preview"], width=220)

    col1, col2 = st.columns([3, 1])
    analyze_clicked = col1.button(T["analyze"], type="primary", use_container_width=True)
    col2.button(T["clear"], on_click=clear_boxes, use_container_width=True)

    if analyze_clicked:
        text = st.session_state.text
        sender = st.session_state.sender
        if image is not None:
            if not get_gemini():
                st.error(T["need_key_image"])
                return
            try:
                with st.spinner(T["reading_image"]):
                    extracted = read_screenshot(image.getvalue(), image.type)
            except Exception:
                st.error(T["image_failed"])
                return
            if str(extracted.get("text", "")).strip() == "":
                st.error(T["image_empty"])
                return
            text = (text + "\n" + str(extracted.get("text", ""))).strip()
            if sender == "":
                sender = str(extracted.get("sender", ""))
            st.caption(T["image_text"] + str(extracted.get("text", ""))[:300])

        if text.strip() == "":
            st.warning(T["empty"])
            return

        with st.status(T["working"], expanded=True) as status:
            st.write("✓ " + T["step_read"])
            st.write("⏳ " + T["step_agents"])
            result = analyze(text, sender, LANG)
            st.write("✓ " + T["step_decision"])
            status.update(label=T["step_done"], state="complete", expanded=False)
        save_analysis(text, sender, result, st.session_state.session_id)
        st.session_state.last_result = {"text": text, "sender": sender, "result": result}
        st.session_state.feedback_sent = False

    if "last_result" in st.session_state:
        last = st.session_state.last_result
        show_report(last["text"], last["sender"], last["result"])


def history_tab():
    history = load_history(20, st.session_state.session_id)
    if len(history) == 0:
        st.caption(T["no_history"])
        return
    st.caption(T["history_note"])
    for item in history:
        st.markdown(
            '<div class="history-row"><span class="pill" style="background:' + COLORS[item["level"]] + '">' +
            str(item["score"]) + "</span><span>" + safe_html(item["text"][:90]) + '</span>'
            '<span class="muted" style="margin-inline-start:auto">' + item["created_at"] + "</span></div>",
            unsafe_allow_html=True,
        )
    if st.button(T["clear_history"]):
        clear_history(st.session_state.session_id)
        st.rerun()


def run_evaluation(file_name):
    with open(file_name, encoding="utf-8") as f:
        test_set = json.load(f)
    caught = 0
    scams = 0
    correct = 0
    false_alarms = 0
    used_gemini = 0
    progress = st.progress(0.0)
    status = st.empty()
    for number, item in enumerate(test_set, start=1):
        status.caption(T["evaluate_running"] + str(number) + " / " + str(len(test_set)))
        result = analyze(item["text"], item["sender"], "ar", explain=False)
        if "gemini" in result["message_result"]["method"]:
            used_gemini = used_gemini + 1
        predicted = "safe"
        if result["final"]["level"] != "Safe":
            predicted = "scam"
        if item["label"] == "scam":
            scams = scams + 1
            if predicted == "scam":
                caught = caught + 1
        elif predicted == "scam":
            false_alarms = false_alarms + 1
        if predicted == item["label"]:
            correct = correct + 1
        progress.progress(number / len(test_set))
        time.sleep(4)
    status.empty()
    method = "rules + gemini (" + str(used_gemini) + "/" + str(len(test_set)) + " used gemini)"
    save_evaluation(file_name, len(test_set), correct, caught, scams, false_alarms, method)
    st.success(T["evaluate_done"])


def stats_tab():
    counts = count_by_level()
    total = counts["Safe"] + counts["Suspicious"] + counts["High Risk"]
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric(T["total"], total)
    col2.metric(T["levels"]["Safe"], counts["Safe"])
    col3.metric(T["levels"]["Suspicious"], counts["Suspicious"])
    col4.metric(T["levels"]["High Risk"], counts["High Risk"])
    col5.metric(T["reports"], count_feedback())
    wrong = count_wrong()
    if wrong > 0:
        st.caption(str(wrong) + " " + T["wrong_reports"])
    if total > 0:
        for level in ["High Risk", "Suspicious", "Safe"]:
            percent = round(counts[level] / total * 100)
            st.markdown(
                '<div style="margin:6px 0"><div style="display:flex;justify-content:space-between">'
                "<span>" + dot(COLORS[level]) + T["levels"][level] + '</span><span class="muted">' +
                str(percent) + "%</span></div>"
                '<div class="bar"><div class="bar-fill" style="width:' + str(percent) + "%;background:" +
                COLORS[level] + '"></div></div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-title">' + T["test_results"] + " (rules only)</div>", unsafe_allow_html=True)
    st.markdown(
        "| Test set | " + T["accuracy"] + " | " + T["caught"] + " | " + T["false_alarms"] + " |\n"
        "|---|---|---|---|\n"
        "| test_set.json (40) | 100% | 20/20 | 0 |\n"
        "| holdout_set.json (20) | 100% | 10/10 | 0 |\n"
        "| holdout_set_2.json (30, new) | 80% | 9/15 | 0 |"
    )

    st.markdown('<div class="section-title">' + T["evaluate_title"] + "</div>", unsafe_allow_html=True)
    st.caption(T["evaluate_note"])
    choice = st.selectbox(T["evaluate_set"], list(TEST_FILES))
    if st.button(T["evaluate_button"], disabled=not get_gemini(), use_container_width=True):
        run_evaluation(TEST_FILES[choice])

    evaluations = load_evaluations()
    if len(evaluations) > 0:
        st.markdown("**" + T["last_eval"] + "**")
        table = "| Date | Test set | " + T["accuracy"] + " | " + T["caught"] + " | " + T["false_alarms"] + " | Method |\n"
        table = table + "|---|---|---|---|---|---|\n"
        for item in evaluations:
            accuracy = round(item["correct"] / item["total"] * 100)
            table = (table + "| " + item["created_at"] + " | " + item["test_file"] + " | " + str(accuracy) + "% | " +
                     str(item["caught"]) + "/" + str(item["scams"]) + " | " + str(item["false_alarms"]) + " | " +
                     item["method"] + " |\n")
        st.markdown(table)


ABOUT_AR = """
**PhishGuard** مشروع طلبة بيكشف رسايل النصب (SMS، واتساب، إيميل) بالعربي والإنجليزي، ومعمول للمستخدم المصري.

#### إزاي بيشتغل؟
الرسالة بتروح لـ 3 agents في نفس الوقت، وبعدين الـ Decision Agent بيجمع رأيهم:

| Agent | بيعمل إيه | الوزن |
|---|---|---|
| نص الرسالة | بيدور على علامات النصب: استعجال، تهديد، جوايز، طلب OTP أو فلوس، انتحال شخصية، استثمار وهمي | 35% |
| اللينكات | بيفحص اللينك **من غير ما يفتحه**: IP، دومين شبه شركة معروفة، عمر الموقع، اللينك المختصر رايح فين، وقايمة جوجل للمواقع الخطيرة | 40% |
| المرسل | بيقارن اسم الشركة اللي في الرسالة برقم أو إيميل المرسل | 25% |
| القرار | بيحسب الدرجة النهائية، وGemini بيكتب الشرح والنصيحة | — |

لو مفيش لينك أو مفيش مرسل، الأوزان بتتوزع على الباقيين.

#### الدرجات
- **0 – 39** آمنة
- **40 – 69** مشبوهة
- **70 – 100** خطر عالي

#### الأمان والخصوصية
- نص الرسالة بيتعامل على إنه **بيانات** مش أوامر، ولو الرسالة حاولت توجّه الذكاء الاصطناعي (زي "ignore previous instructions") ده بيتحسب علامة نصب.
- أرقام الكروت والحسابات بتتخبى قبل الحفظ.
- السجل بيظهر لك إنت بس في الجلسة بتاعتك.
- المفاتيح محفوظة في Streamlit Secrets ومش موجودة في الكود.

> PhishGuard أداة للتوعية ومش بتضمن 100%. لو شاكك في رسالة، كلّم الجهة من رقمها الرسمي.
"""

ABOUT_EN = """
**PhishGuard** is a student project that detects scam messages (SMS, WhatsApp, email) in Arabic and English, built for Egyptian users.

#### How does it work?
The message goes to 3 agents at the same time, then the Decision Agent combines their opinions:

| Agent | What it does | Weight |
|---|---|---|
| Message text | Looks for scam signs: urgency, threats, prizes, OTP or money requests, impersonation, fake investments | 35% |
| Links | Checks links **without opening them**: IP addresses, look-alike brand domains, domain age, where a short link leads, and Google's list of dangerous sites | 40% |
| Sender | Compares the company named in the message with the sender's number or email | 25% |
| Decision | Computes the final score; Gemini writes the explanation and advice | — |

If there is no link or no sender, the weights are shared between the other agents.

#### Levels
- **0 – 39** Safe
- **40 – 69** Suspicious
- **70 – 100** High Risk

#### Safety and privacy
- The message is treated as **data**, not instructions. If it tries to give orders to the AI (like "ignore previous instructions"), that counts as a scam sign.
- Card and account numbers are hidden before saving.
- You only see your own history in your session.
- API keys are stored in Streamlit Secrets, never in the code.

> PhishGuard is an awareness tool and is not 100% guaranteed. If in doubt, contact the company through its official number.
"""


def mask_email(address):
    name, domain = address.split("@")
    return name[:3] + "****@" + domain


def show_gmail_chart(reports):
    days = []
    counts = {"Safe": [], "Suspicious": [], "High Risk": []}
    for item in reversed(reports):
        day = item.get("day", "")
        if day not in days:
            days.append(day)
            for level in counts:
                counts[level].append(0)
        counts[item["level"]][days.index(day)] = counts[item["level"]][days.index(day)] + 1
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(T["gmail_total"], len(reports))
    col2.metric(T["levels"]["Safe"], sum(counts["Safe"]))
    col3.metric(T["levels"]["Suspicious"], sum(counts["Suspicious"]))
    col4.metric(T["levels"]["High Risk"], sum(counts["High Risk"]))
    st.caption(T["gmail_chart"])
    biggest = 1
    for i in range(len(days)):
        total = counts["Safe"][i] + counts["Suspicious"][i] + counts["High Risk"][i]
        if total > biggest:
            biggest = total
    html = '<div class="chart">'
    for i in range(len(days)):
        column = ""
        for level in ["High Risk", "Suspicious", "Safe"]:
            if counts[level][i] > 0:
                height = str(round(counts[level][i] / biggest * 130))
                column = column + ('<div title="' + T["levels"][level] + ": " + str(counts[level][i]) +
                                   '" style="height:' + height + "px;background:" + COLORS[level] + '"></div>')
        html = html + ('<div class="chart-day"><div class="chart-bar">' + column + '</div><div class="muted">' +
                       days[i] + "</div></div>")
    html = html + "</div><div>"
    for level in ["Safe", "Suspicious", "High Risk"]:
        html = html + '<span style="margin-inline-end:16px">' + dot(COLORS[level]) + T["levels"][level] + "</span>"
    st.markdown(html + "</div>", unsafe_allow_html=True)


def gmail_tab():
    address = get_secret("GMAIL_ADDRESS")
    password = get_secret("GMAIL_APP_PASSWORD")
    admin = get_secret("ADMIN_PASSWORD")
    st.subheader(T["gmail_title"])
    if not address or not password or not admin:
        st.info(T["gmail_not_set"])
        return

    if not st.session_state.get("gmail_admin"):
        typed = st.text_input(T["gmail_login"], type="password", key="gmail_password", autocomplete="off")
        if st.button(T["gmail_enter"], type="primary"):
            if hmac.compare_digest(typed.encode(), str(admin).encode()):
                st.session_state.gmail_admin = True
                st.rerun()
            else:
                st.error(T["gmail_wrong"])
        return

    if len(clean_login(address, password)[1]) != 16:
        st.error(T["gmail_bad_password"])
        return

    try:
        info = get_status(address, password)
    except Exception as error:
        st.error(T["gmail_error"] + str(error)[:150])
        return

    state = T["gmail_on"]
    color = COLORS["Safe"]
    if info["paused"]:
        state = T["gmail_off"]
        color = COLORS["High Risk"]
    st.markdown('<div class="agent-card"><b>' + T["gmail_connected"] + ":</b> " + safe_html(mask_email(address)) +
                "<br>" + dot(color) + " " + state + "</div>", unsafe_allow_html=True)

    left, right = st.columns(2)
    if info["paused"]:
        if left.button(T["gmail_start"], type="primary", use_container_width=True):
            set_paused(address, password, False)
            st.rerun()
    else:
        if left.button(T["gmail_stop"], use_container_width=True):
            set_paused(address, password, True)
            st.rerun()
    if right.button(T["gmail_check_now"], type="primary", use_container_width=True):
        with st.spinner(T["gmail_checking"]):
            report_to = get_secret("REPORT_TO") or address
            checked = check_inbox(address, password.replace(" ", ""), report_to, LANG)
        st.success(T["gmail_checked"].format(len(checked)))
        info = get_status(address, password)

    if len(info["reports"]) > 0:
        show_gmail_chart(info["reports"])

    st.markdown("#### " + T["gmail_recent"])
    if len(info["reports"]) == 0:
        st.caption(T["gmail_none"])
    for item in info["reports"][:10]:
        st.markdown(dot(COLORS[item["level"]]) + " <b>" + item["level"] + " " + safe_html(item["score"]) + "</b> · " +
                    safe_html(item["subject"][:70]) + ' <span style="color:var(--muted);font-size:0.85em">' +
                    safe_html(item["date"]) + "</span>", unsafe_allow_html=True)

    if st.button(T["gmail_logout"]):
        st.session_state.gmail_admin = False
        st.rerun()


def about_tab():
    if LANG == "en":
        st.markdown(ABOUT_EN)
    else:
        st.markdown(ABOUT_AR)
    st.link_button(T["github"], REPO_URL, use_container_width=True)


st.markdown('<div class="top"><div class="logo">' + LOGO + '</div><div><h1>PhishGuard</h1><p>' +
            T["tagline"] + "</p></div></div>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs(T["tabs"])
with tab1:
    check_tab()
with tab2:
    gmail_tab()
with tab3:
    history_tab()
with tab4:
    stats_tab()
with tab5:
    about_tab()

