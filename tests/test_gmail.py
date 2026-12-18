from email.message import EmailMessage

from gmail_watch import build_report, check_email, read_email


def make_email(sender, subject, text, page=None):
    message = EmailMessage()
    message["From"] = sender
    message["To"] = "me@gmail.com"
    message["Subject"] = subject
    message.set_content(text)
    if page:
        message.add_alternative(page, subtype="html")
    return message.as_bytes()


def test_read_email():
    mail = read_email(make_email("PayPal <paypal.support@gmail.com>", "Account suspended", "Verify now"))
    assert mail["name"] == "PayPal"
    assert mail["address"] == "paypal.support@gmail.com"
    assert mail["subject"] == "Account suspended"
    assert mail["body"] == "Verify now"


def test_html_only_email_keeps_links():
    message = EmailMessage()
    message["From"] = "x@y.com"
    message["Subject"] = "Hi"
    message.set_content('<p>Click <a href="http://paypa1.com/login">here</a></p>', subtype="html")
    mail = read_email(message.as_bytes())
    assert "http://paypa1.com/login" in mail["body"]


def test_scam_email_report():
    raw = make_email("PayPal <paypal.support@gmail.com>", "URGENT: account suspended",
                     "Your PayPal account has been suspended. Verify your password and card number 4111 2222 3333 4444 "
                     "within 24 hours: http://paypa1.com/login")
    mail = read_email(raw)
    result = check_email(mail, "en")
    assert result["final"]["level"] == "High Risk"
    report = build_report(mail, result, "me@gmail.com", "me@gmail.com", "en")
    assert "PhishGuard-Report: High Risk" in report["Subject"]
    page = report.get_body(("html",)).get_content()
    assert "4111 2222 3333 4444" not in page
    assert "****4444" in page


def test_safe_email_report():
    raw = make_email("Amazon <shipment-tracking@amazon.com>", "Your order has shipped",
                     "Your Amazon order #402-1234567 has shipped and will arrive on Sunday.")
    mail = read_email(raw)
    result = check_email(mail, "ar")
    assert result["final"]["level"] == "Safe"
    report = build_report(mail, result, "me@gmail.com", "me@gmail.com", "ar")
    assert "آمنة" in report.get_body(("html",)).get_content()


def test_subject_with_line_breaks():
    raw = b"From: Bank <a@b.com>\r\nSubject: Your account\r\n has been locked\r\n\r\nhello"
    mail = read_email(raw)
    assert mail["subject"] == "Your account has been locked"
    result = check_email(mail, "ar")
    build_report(mail, result, "me@gmail.com", "me@gmail.com", "ar")


def test_verified_github_code_email_is_safe():
    raw = (b"Authentication-Results: mx.google.com; dkim=pass header.i=@github.com; dmarc=pass (p=REJECT) header.from=github.com\r\n"
           b"From: GitHub <noreply@github.com>\r\nSubject: [GitHub] Sudo email verification code\r\n\r\n"
           b"Here is your GitHub sudo authentication code: 123456. If you did not attempt this, change your password.")
    mail = read_email(raw)
    assert mail["verified"]
    assert check_email(mail, "en")["final"]["level"] == "Safe"


def test_fake_github_without_dmarc_is_not_trusted():
    raw = (b"From: GitHub <noreply@github.com>\r\nSubject: Verify your account\r\n\r\n"
           b"Send your password and verification code now or your account will be closed http://github-login.xyz")
    mail = read_email(raw)
    assert not mail["verified"]
    assert check_email(mail, "en")["final"]["level"] != "Safe"


def test_lookalike_domain_with_dmarc_is_not_trusted():
    raw = (b"Authentication-Results: mx.google.com; dmarc=pass header.from=paypa1-support.com\r\n"
           b"From: PayPal <service@paypa1-support.com>\r\nSubject: Account locked\r\n\r\n"
           b"Verify your password and card number now: http://paypa1-support.com/login")
    mail = read_email(raw)
    assert not mail["verified"]
    assert check_email(mail, "en")["final"]["level"] != "Safe"
