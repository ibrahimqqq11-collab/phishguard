from datetime import datetime

from fpdf import FPDF

from texts import UI, translate_reason
from tools import mask_sensitive

COLORS = {"Safe": (46, 125, 50), "Suspicious": (239, 143, 0), "High Risk": (198, 40, 40)}
DARK = (14, 42, 71)
GREY = (91, 107, 125)


def write_line(pdf, text, size, align, color=DARK, bold=False, height=7):
    style = ""
    if bold:
        style = "B"
    pdf.set_font("Cairo", style, size)
    pdf.set_text_color(color[0], color[1], color[2])
    pdf.multi_cell(0, height, text, align=align, new_x="LMARGIN", new_y="NEXT")


def write_title(pdf, text, align):
    pdf.ln(3)
    write_line(pdf, text, 13, align, DARK, True, 8)


def make_pdf_report(text, sender, result, lang="ar"):
    T = UI[lang]
    align = "R"
    if lang == "en":
        align = "L"
    final = result["final"]
    color = COLORS[final["level"]]

    pdf = FPDF()
    pdf.add_page()
    pdf.set_margins(18, 16, 18)
    pdf.add_font("Cairo", "", "fonts/Cairo-Regular.ttf")
    pdf.add_font("Cairo", "B", "fonts/Cairo-Bold.ttf")
    pdf.set_text_shaping(True)

    pdf.set_fill_color(DARK[0], DARK[1], DARK[2])
    pdf.rect(0, 0, 210, 28, "F")
    pdf.set_xy(18, 8)
    pdf.set_font("Cairo", "B", 20)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 12, "PhishGuard", align=align)
    pdf.set_xy(18, 34)

    write_line(pdf, datetime.now().strftime("%Y-%m-%d %H:%M"), 9, align, GREY)
    pdf.ln(2)
    pdf.set_fill_color(color[0], color[1], color[2])
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Cairo", "B", 18)
    level_text = T["levels"][final["level"]] + "  " + str(final["score"]) + "/100"
    pdf.cell(0, 16, level_text, align="C", fill=True, new_x="LMARGIN", new_y="NEXT")
    write_line(pdf, T["level_text"][final["level"]], 10, "C", GREY)

    write_title(pdf, T["message"], align)
    write_line(pdf, mask_sensitive(text), 10, align)
    if sender:
        write_line(pdf, T["sender"] + ": " + sender, 10, align, GREY)

    write_title(pdf, T["summary"], align)
    write_line(pdf, final["explanation"], 10, align)

    write_title(pdf, T["reasons"], align)
    for reason in final["top_reasons"]:
        write_line(pdf, "• " + translate_reason(reason, lang), 10, align)

    write_title(pdf, T["advice"], align)
    for tip in final["advice"]:
        write_line(pdf, "• " + tip, 10, align)

    write_title(pdf, T["agents"], align)
    for name, title in T["agent_names"].items():
        part = result.get(name + "_result")
        score = "-"
        if part is not None and part["score"] is not None:
            score = str(part["score"]) + "/100"
        write_line(pdf, title + ": " + score, 10, align)

    pdf.ln(4)
    write_line(pdf, T["pdf_note"], 8, "C", GREY)
    return bytes(pdf.output())
