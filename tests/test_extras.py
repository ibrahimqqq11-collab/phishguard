from graph import analyze
from report import make_pdf_report
from tools import find_marks


def test_marks_words_and_links():
    text = "تم إيقاف حسابك، ادخل على http://nbe-secure-login.xyz فورا وابعت كود OTP"
    found = []
    for start, end, kind in find_marks(text):
        found.append((text[start:end], kind))
    assert ("http://nbe-secure-login.xyz", "link") in found
    assert ("OTP", "word") in found


def test_no_marks_for_warning_message():
    assert find_marks("Your OTP is 4455. Do not share it with anyone.") == []


def test_pdf_report():
    text = "Pay the fee now at http://amaz0n-track.top"
    result = analyze(text, "", "en", explain=False)
    pdf = make_pdf_report(text, "", result, "en")
    assert pdf.startswith(b"%PDF")
    pdf = make_pdf_report("ابعت الرقم السري", "", analyze("ابعت الرقم السري", "", "ar", explain=False), "ar")
    assert pdf.startswith(b"%PDF")
