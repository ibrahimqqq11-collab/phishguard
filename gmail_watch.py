import email
import html
import imaplib
import re
import smtplib
from email.header import decode_header
from email.message import EmailMessage
from email.utils import parseaddr

from agents import get_secret
from graph import analyze
from texts import translate_reason
from tools import FREE_EMAIL_DOMAINS, lookalike_brand, mask_sensitive

REPORT_TAG = "PhishGuard-Report"
CHECKED_LABEL = "PhishGuard"
PAUSED_LABEL = "PhishGuard-Paused"
SEARCH = "newer_than:1d -label:" + CHECKED_LABEL + " -subject:" + REPORT_TAG
LEVEL_COLORS = {"Safe": "#16a34a", "Suspicious": "#d97706", "High Risk": "#dc2626"}
LEVEL_ARABIC = {"Safe": "آمنة", "Suspicious": "مشبوهة", "High Risk": "خطر عالي"}


def decode_text(value):
    if not value:
        return ""
    result = ""
    for part, charset in decode_header(value):
        if isinstance(part, bytes):
            result = result + part.decode(charset or "utf-8", errors="replace")
        else:
            result = result + part
    return result


def html_to_text(page):
    page = re.sub(r"(?is)<(script|style).*?</\1>", " ", page)
    page = re.sub(r'(?is)<a [^>]*href="([^"]+)"[^>]*>', r" \1 ", page)
    page = re.sub(r"(?s)<[^>]+>", " ", page)
    page = html.unescape(page)
    return re.sub(r"\s+", " ", page).strip()


def get_body(message):
    plain = ""
    rich = ""
    for part in message.walk():
        if part.get_content_maintype() == "multipart":
            continue
        if part.get("Content-Disposition", "").startswith("attachment"):
            continue
        data = part.get_payload(decode=True)
        if data is None:
            continue
        text = data.decode(part.get_content_charset() or "utf-8", errors="replace")
        if part.get_content_type() == "text/plain" and not plain:
            plain = text
        if part.get_content_type() == "text/html" and not rich:
            rich = html_to_text(text)
    if plain.strip():
        return plain.strip()
    return rich


def dmarc_passed(message, address):
    domain = address.split("@")[-1].lower()
    for header in message.get_all("Authentication-Results") or []:
        header = header.lower()
        if "dmarc=pass" in header and "header.from=" + domain in header:
            return True
    return False


def read_email(raw):
    message = email.message_from_bytes(raw)
    name, address = parseaddr(decode_text(message.get("From")))
    subject = decode_text(message.get("Subject"))
    body = get_body(message)
    name = " ".join(name.split())
    subject = " ".join(subject.split())
    domain = address.split("@")[-1].lower()
    verified = False
    if dmarc_passed(message, address) and domain not in FREE_EMAIL_DOMAINS and lookalike_brand(domain) is None:
        verified = True
    return {"name": name, "address": address, "subject": subject, "body": body, "verified": verified}


def check_email(mail, lang="ar"):
    text = mail["subject"] + "\n" + mail["name"] + "\n" + mail["body"][:3000]
    result = analyze(text, mail["address"], lang=lang)
    final = result["final"]
    url_score = 0
    if result.get("url_result"):
        url_score = result["url_result"]["score"]
    if mail.get("verified") and url_score < 70 and final["score"] >= 40:
        domain = mail["address"].split("@")[-1]
        final["score"] = 20
        final["level"] = "Safe"
        final["top_reasons"] = ["الإيميل جاي فعلًا من الدومين الرسمي (" + domain + ") وGmail اتأكد إن محدش منتحل اسمه"] + final["top_reasons"][:2]
        final["explanation"] = "This email really comes from " + domain + " (checked by Gmail), so it is safe. Still, never share your codes with anyone."
        if lang == "ar":
            final["explanation"] = "الإيميل ده جاي فعلًا من " + domain + " وجوجل اتأكد من ده، فهو آمن. بس برضو متدّيش الكود لأي حد."
        final["advice"] = ["متدّيش أي كود أو باسورد لحد، حتى لو قال إنه من الشركة."]
    return result


def reason_text(reason, lang):
    if lang == "en":
        return translate_reason(reason, "en")
    return reason


def build_report(mail, result, report_to, sender_address, lang="ar"):
    final = result["final"]
    level = final["level"]
    color = LEVEL_COLORS[level]
    title = level
    if lang == "ar":
        title = LEVEL_ARABIC[level]
    warning = ""
    if level == "High Risk":
        warning = "⚠ "

    report = EmailMessage()
    report["Subject"] = warning + REPORT_TAG + ": " + level + " " + str(final["score"]) + " - " + mail["subject"][:80]
    report["From"] = sender_address
    report["To"] = report_to

    reasons = []
    for reason in final["top_reasons"]:
        reasons.append(reason_text(reason, lang))
    preview = mask_sensitive(mail["body"][:400])

    lines = [
        "PhishGuard: " + title + " (" + str(final["score"]) + "/100)",
        "From: " + mail["name"] + " <" + mail["address"] + ">",
        "Subject: " + mail["subject"],
        "",
        final["explanation"],
        "",
    ]
    for reason in reasons:
        lines.append("- " + reason)
    lines.append("")
    for tip in final["advice"]:
        lines.append("* " + tip)
    report.set_content("\n".join(lines))

    direction = "rtl"
    if lang == "en":
        direction = "ltr"
    reason_items = ""
    for reason in reasons:
        reason_items = reason_items + "<li>" + html.escape(reason) + "</li>"
    advice_items = ""
    for tip in final["advice"]:
        advice_items = advice_items + "<li>" + html.escape(tip) + "</li>"
    page = (
        '<div dir="' + direction + '" style="font-family:Segoe UI,Tahoma,Arial,sans-serif;max-width:620px;margin:auto;'
        'border:1px solid #e2e8f0;border-radius:14px;overflow:hidden">'
        '<div style="background:#0f172a;color:#fff;padding:16px 22px;font-size:18px;font-weight:700">PhishGuard</div>'
        '<div style="padding:22px">'
        '<div style="display:inline-block;background:' + color + ';color:#fff;border-radius:20px;padding:6px 16px;'
        'font-weight:700;font-size:18px">' + html.escape(title) + " · " + str(final["score"]) + "/100</div>"
        '<p style="color:#475569;margin:16px 0 4px">' + html.escape(mail["name"]) + " &lt;" + html.escape(mail["address"]) + "&gt;</p>"
        '<p style="font-weight:700;margin:0 0 14px">' + html.escape(mail["subject"]) + "</p>"
        '<p style="line-height:1.6">' + html.escape(final["explanation"]) + "</p>"
        '<ul style="line-height:1.7">' + reason_items + "</ul>"
        '<div style="background:#f1f5f9;border-radius:10px;padding:12px 16px;margin-top:12px">'
        '<ul style="margin:0;line-height:1.7">' + advice_items + "</ul></div>"
        '<p style="color:#94a3b8;font-size:12px;margin-top:18px;white-space:pre-wrap">' + html.escape(preview) + "</p>"
        "</div></div>"
    )
    report.add_alternative(page, subtype="html")
    return report


def clean_login(address, password):
    address = "".join(ch for ch in str(address) if ch.isascii() and not ch.isspace())
    password = "".join(ch for ch in str(password) if ch.isascii() and ch.isalnum())
    return address, password


def check_inbox(address, password, report_to="", lang="ar", limit=10):
    address, password = clean_login(address, password)
    if not report_to:
        report_to = address
    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    imap.login(address, password)
    imap.select("INBOX")
    status, data = imap.uid("SEARCH", "X-GM-RAW", '"' + SEARCH + '"')
    uids = data[0].split()[-limit:]

    checked = []
    if len(uids) > 0:
        smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465)
        smtp.login(address, password)
        for uid in uids:
            status, parts = imap.uid("FETCH", uid, "(BODY.PEEK[])")
            mail = read_email(parts[0][1])
            if REPORT_TAG in mail["subject"]:
                imap.uid("STORE", uid, "+X-GM-LABELS", CHECKED_LABEL)
                continue
            try:
                result = check_email(mail, lang)
                smtp.send_message(build_report(mail, result, report_to, address, lang))
            except Exception as error:
                print("Could not check one email:", str(error)[:200])
                continue
            imap.uid("STORE", uid, "+X-GM-LABELS", CHECKED_LABEL)
            checked.append({"subject": mail["subject"], "from": mail["address"],
                            "score": result["final"]["score"], "level": result["final"]["level"]})
        smtp.quit()
    imap.logout()
    return checked


def open_inbox(address, password):
    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    address, password = clean_login(address, password)
    imap.login(address, password)
    return imap


def is_paused(imap):
    status, data = imap.list('""', PAUSED_LABEL)
    return data[0] is not None


def set_paused(address, password, paused):
    imap = open_inbox(address, password)
    if paused and not is_paused(imap):
        imap.create(PAUSED_LABEL)
    if not paused and is_paused(imap):
        imap.delete(PAUSED_LABEL)
    imap.logout()


def get_status(address, password, limit=50):
    imap = open_inbox(address, password)
    paused = is_paused(imap)
    imap.select("INBOX", readonly=True)
    status, data = imap.uid("SEARCH", "X-GM-RAW", '"subject:' + REPORT_TAG + ' newer_than:7d"')
    uids = data[0].split()[-limit:]
    reports = []
    for uid in reversed(uids):
        status, parts = imap.uid("FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (SUBJECT DATE)])")
        header = email.message_from_bytes(parts[0][1])
        subject = " ".join(decode_text(header.get("Subject")).split())
        subject = subject.replace("⚠ ", "").replace(REPORT_TAG + ": ", "")
        level = "Safe"
        for name in ["High Risk", "Suspicious"]:
            if subject.startswith(name):
                level = name
        rest = subject[len(level):].strip()
        score = rest.split(" ")[0]
        title = rest[len(score):].strip(" -")
        day = ""
        try:
            day = email.utils.parsedate_to_datetime(header.get("Date", "")).strftime("%m-%d")
        except Exception:
            pass
        reports.append({"date": header.get("Date", "")[:22], "day": day, "level": level, "score": score,
                        "subject": title})
    imap.logout()
    return {"paused": paused, "reports": reports}


def main():
    address = get_secret("GMAIL_ADDRESS")
    password = get_secret("GMAIL_APP_PASSWORD")
    if not address or not password:
        print("Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD first.")
        return
    imap = open_inbox(address, password)
    paused = is_paused(imap)
    imap.logout()
    if paused:
        print("Gmail watch is paused from the website.")
        return
    report_to = get_secret("REPORT_TO") or address
    lang = get_secret("REPORT_LANG") or "ar"
    checked = check_inbox(address, password.replace(" ", ""), report_to, lang)
    print("Checked", len(checked), "new emails")
    for item in checked:
        print(item["level"], item["score"], "-", item["from"])


if __name__ == "__main__":
    main()
