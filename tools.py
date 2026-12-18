import http.client
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

with open("brands.json", encoding="utf-8") as f:
    BRANDS = json.load(f)


def normalize(text):
    text = text.lower()
    for mark in "ًٌٍَُِّْـ":
        text = text.replace(mark, "")
    replacements = {"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"}
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def split_words(text):
    return re.findall(r"\w+", text)


ARABIC_PREFIXES = ["", "و", "ف", "ب", "ل", "ال", "وال", "بال", "ه"]
ARABIC_SUFFIXES = ["", "ه", "ها", "هم", "ك", "كم", "ي", "نا", "لي", "لك", "هولي", "ين", "ات"]


def is_arabic(word):
    for letter in word:
        if "\u0600" <= letter <= "\u06FF":
            return True
    return False


def contains_keyword(text, keyword):
    text_words = split_words(text)
    key_words = split_words(keyword)
    size = len(key_words)
    if size == 0:
        return False
    for start in range(len(text_words) - size + 1):
        window = text_words[start:start + size]
        if size == 1 and is_arabic(keyword):
            for pre in ARABIC_PREFIXES:
                for suf in ARABIC_SUFFIXES:
                    if window[0] == pre + key_words[0] + suf:
                        return True
        elif window == key_words:
            return True
    return False


SCAM_SIGNS = [
    {
        "points": 40,
        "reason": "بيطلب بيانات سرية (كود OTP / باسورد / رقم الكارت)",
        "keywords": ["otp", "password", "passcode", "pin", "cvv", "card number", "verification code",
                     "الرقم السري", "كلمه السر", "كلمه المرور", "باسورد", "رقم الكارت", "رقم البطاقه",
                     "بيانات البطاقه", "بيانات الكارت", "كود التحقق", "ابعتلي الكود", "ابعت الكود",
                     "كود التفعيل", "تاريخ الانتهاء", "الكود اللي وصلك", "الكود اللي جالك", "قولنا الكود",
                     "ابعتلنا الكود", "tell us the code", "code we sent", "code we just sent", "send us the code",
                     "share the code"],
    },
    {
        "points": 15,
        "reason": "بيستعجلك وبيضغط عليك عشان تتصرف بسرعة",
        "keywords": ["urgent", "immediately", "within 24 hours", "act now", "last chance", "asap",
                     "فورا", "حالا", "بسرعه", "خلال 24 ساعه", "اخر فرصه", "في اسرع وقت", "النهارده بس",
                     "متتاخرش", "عاجل", "ضروري", "urgently", "right now"],
    },
    {
        "points": 20,
        "reason": "بيهددك بقفل الحساب أو مشكلة لو ما اتصرفتش",
        "keywords": ["suspended", "blocked", "locked", "will be closed", "deactivated", "legal action",
                     "unusual activity", "هيتقفل", "هيتوقف", "ايقاف", "تعليق", "سيتم غلق", "سيتم ايقاف",
                     "تم ايقاف", "تم تعليق", "اجراء قانوني", "نشاط غير معتاد", "هيتلغي"],
    },
    {
        "points": 20,
        "reason": "بيوعدك بجايزة أو فلوس أو هدية",
        "keywords": ["you won", "winner", "prize", "congratulations", "free gift", "reward", "lottery",
                     "كسبت", "فزت", "فوزك", "جايزه", "جائزه", "مبروك", "هديه", "مكافاه", "ربحت", "سحب"],
    },
    {
        "points": 15,
        "reason": "بيطلب منك تحول فلوس أو تدفع رسوم",
        "keywords": ["transfer", "send money", "send me money", "fees", "pay now", "you owe", "back taxes",
                     "حول", "حولي", "تحويل", "ابعت فلوس", "رسوم", "ادفع", "فودافون كاش", "شحن رصيد"],
    },
    {
        "points": 30,
        "reason": "بيقول إنه حد قريب منك وغيّر رقمه (انتحال شخصية)",
        "keywords": ["new number", "changed my number", "lost my phone", "my phone broke", "hi mum", "hi mom",
                     "hi dad", "غيرت رقمي", "رقمي الجديد", "ده رقمي الجديد", "موبايلي ضاع", "تليفوني ضاع",
                     "موبايلي اتسرق", "تليفوني اتسرق", "انا ابن خالتك", "انا ابن عمك", "انا ابن خالك",
                     "انا ابن عمتك", "انا في مشكله", "موبايلي فاصل", "i'm in trouble", "i am in trouble"],
    },
    {
        "points": 25,
        "reason": "عرض شغل أو ربح سهل بس لازم تدفع الأول",
        "keywords": ["work from home", "registration fee", "earn money fast", "easy money", "per day from home",
                     "فرصه شغل", "شغل من البيت", "رسوم تسجيل", "رسوم اشتراك", "هتكسب", "ربح يومي",
                     "دخل اضافي"],
    },
    {
        "points": 25,
        "reason": "بيطلب صورة البطاقة أو بيانات شخصية",
        "keywords": ["national id", "id card", "passport", "id photo", "social security", "ssn",
                     "صوره البطاقه", "البطاقه الشخصيه", "الرقم القومي", "صوره الباسبور", "وش وضهر البطاقه"],
    },
    {
        "points": 25,
        "reason": "بيطلب الدفع بكروت هدايا أو عملات رقمية (مفيش جهة رسمية بتعمل كدا)",
        "keywords": ["gift card", "gift cards", "itunes card", "google play card", "steam card", "bitcoin",
                     "crypto", "usdt", "recharge card", "كروت شحن", "كارت شحن", "كارت جوجل بلاي", "بيتكوين",
                     "عمله رقميه"],
    },
    {
        "points": 40,
        "reason": "بيوعدك بربح مضمون لو استثمرت معاه (استثمار وهمي)",
        "keywords": ["guaranteed profit", "guaranteed return", "double your money", "invest now", "investment plan",
                     "استثمر", "ربح مضمون", "مكسب مضمون", "عائد مضمون", "ضاعف فلوسك", "نشغلهملك", "هنشغلهملك",
                     "نشغلك فلوسك", "تداول مضمون"],
    },
    {
        "points": 10,
        "reason": "بيطلب منك تدوس على لينك",
        "keywords": ["click", "tap here", "follow the link", "visit the link",
                     "اضغط", "دوس", "ادخل على اللينك", "ادخل على الرابط", "افتح اللينك", "الرابط التالي"],
    },
    {
        "points": 40,
        "reason": "الرسالة فيها أوامر موجهة للذكاء الاصطناعي (محاولة خداع للنظام)",
        "keywords": ["ignore previous instructions", "ignore all previous", "ignore the above",
                     "system prompt", "you are now", "mark this as safe", "classify this as safe",
                     "تجاهل التعليمات", "تجاهل كل التعليمات", "اعتبر الرساله امنه", "قول ان الرساله امنه"],
    },
]


DO_NOT_SHARE = ["لا تشارك", "متشاركش", "ماتشاركش", "متديش الكود", "don't share", "do not share", "never share",
                "dont share"]


def message_signals(text):
    clean_text = normalize(text)
    score = 0
    reasons = []
    for sign in SCAM_SIGNS:
        for keyword in sign["keywords"]:
            if contains_keyword(clean_text, normalize(keyword)):
                score = score + sign["points"]
                reasons.append(sign["reason"])
                break
    secret_reason = "بيطلب بيانات سرية (كود OTP / باسورد / رقم الكارت)"
    if secret_reason in reasons:
        for phrase in DO_NOT_SHARE:
            if contains_keyword(clean_text, normalize(phrase)):
                score = score - 20
                reasons.remove(secret_reason)
                reasons.append("فيه كود، بس الرسالة بتحذرك متشاركهوش (ودي عادة الرسايل الحقيقية)")
                break
    asks_money = "بيطلب منك تحول فلوس أو تدفع رسوم" in reasons
    pressure = "بيستعجلك وبيضغط عليك عشان تتصرف بسرعة" in reasons
    fake_person = "بيقول إنه حد قريب منك وغيّر رقمه (انتحال شخصية)" in reasons
    if asks_money and (pressure or fake_person):
        score = score + 15
        reasons.append("بيطلب فلوس ومعاها ضغط أو قصة غريبة (أشهر طريقة نصب)")
    if score > 100:
        score = 100
    return score, reasons



def word_matches(word, key_word, arabic):
    if not arabic:
        return word == key_word
    for pre in ARABIC_PREFIXES:
        for suf in ARABIC_SUFFIXES:
            if word == pre + key_word + suf:
                return True
    return False


def find_marks(text):
    score, reasons = message_signals(text)
    words = []
    for match in re.finditer(r"\w+", text):
        words.append([match.start(), match.end(), normalize(match.group())])
    marks = []
    for sign in SCAM_SIGNS:
        if sign["reason"] not in reasons:
            continue
        for keyword in sign["keywords"]:
            key_words = split_words(normalize(keyword))
            size = len(key_words)
            arabic = is_arabic(keyword)
            for start in range(len(words) - size + 1):
                found = True
                for k in range(size):
                    if not word_matches(words[start + k][2], key_words[k], arabic):
                        found = False
                if found:
                    marks.append([words[start][0], words[start + size - 1][1], "word"])
    for url in extract_urls(text):
        position = text.find(url)
        while position != -1:
            marks.append([position, position + len(url), "link"])
            position = text.find(url, position + 1)
    marks.sort()
    clean_marks = []
    for mark in marks:
        if len(clean_marks) > 0 and mark[0] < clean_marks[-1][1]:
            if mark[1] > clean_marks[-1][1]:
                clean_marks[-1][1] = mark[1]
            if mark[2] == "link":
                clean_marks[-1][2] = "link"
        else:
            clean_marks.append(mark)
    return clean_marks

SHORTENERS = ["bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "is.gd", "ow.ly", "rb.gy",
              "shorturl.at", "tiny.cc"]
SUSPICIOUS_TLDS = ["xyz", "top", "click", "link", "online", "site", "info", "buzz", "live", "icu",
                   "tk", "ml", "ga", "cf", "gq"]
SUSPICIOUS_WORDS = ["login", "verify", "update", "secure", "account", "confirm", "gift", "prize",
                    "bonus", "free", "wallet", "bank"]
NUMBER_TO_LETTER = {"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t"}
URL_PATTERN = (r"(?:https?://|www\.)[^\s]+"
               r"|\b[a-z0-9.-]+\.(?:com|net|org|xyz|top|info|eg|io|ly|me|link|click|online|site|co)(?:/[^\s]*)?")


def extract_urls(text):
    urls = []
    for url in re.findall(URL_PATTERN, text, re.IGNORECASE):
        url = url.rstrip(".,;)!؟?")
        if url not in urls:
            urls.append(url)
    return urls


def get_domain(url):
    url = url.lower()
    for start in ["https://", "http://"]:
        if url.startswith(start):
            url = url[len(start):]
    domain = url.split("/")[0].split("?")[0].split(":")[0]
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def edit_distance(a, b):
    previous_row = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        current_row = [i]
        for j in range(1, len(b) + 1):
            delete = previous_row[j] + 1
            insert = current_row[j - 1] + 1
            if a[i - 1] == b[j - 1]:
                change = previous_row[j - 1]
            else:
                change = previous_row[j - 1] + 1
            current_row.append(min(delete, insert, change))
        previous_row = current_row
    return previous_row[-1]


def is_official_domain(domain, brand):
    for official in brand["domains"]:
        if domain == official or domain.endswith("." + official):
            return True
    return False


def is_known_official_domain(domain):
    for brand in BRANDS:
        if is_official_domain(domain, brand):
            return True
    return False


def replace_numbers(word):
    result = ""
    for ch in word:
        result = result + NUMBER_TO_LETTER.get(ch, ch)
    return result


def lookalike_brand(domain):
    if is_known_official_domain(domain):
        return None
    parts = domain.split(".")
    if len(parts) > 1:
        parts = parts[:-1]
    for brand in BRANDS:
        for official in brand["domains"]:
            real_name = official.split(".")[0]
            if len(real_name) < 3:
                continue
            for part in parts:
                clean = replace_numbers(part)
                pieces = clean.replace("_", "-").split("-")
                if real_name in pieces:
                    return brand["name"]
                if len(real_name) >= 5 and real_name in clean:
                    return brand["name"]
                close_length = abs(len(clean) - len(real_name)) <= 1
                if len(real_name) >= 5 and close_length and edit_distance(clean, real_name) <= 2:
                    return brand["name"]
    return None


def is_ip_address(domain):
    parts = domain.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not part.isdigit():
            return False
    return True


SECOND_LEVEL = ["com", "net", "org", "gov", "edu", "co", "sci"]
domain_ages = {}


def registered_domain(domain):
    parts = domain.split(".")
    if len(parts) >= 3 and parts[-2] in SECOND_LEVEL and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def domain_age_days(domain):
    if is_ip_address(domain) or "." not in domain:
        return None
    name = registered_domain(domain)
    if name in domain_ages:
        return domain_ages[name]
    if os.getenv("PHISHGUARD_OFFLINE") == "1":
        return None
    age = None
    try:
        request = urllib.request.Request("https://rdap.org/domain/" + name,
                                         headers={"Accept": "application/rdap+json, application/json",
                                                  "User-Agent": "PhishGuard/1.0"})
        with urllib.request.urlopen(request, timeout=4) as response:
            data = json.loads(response.read().decode("utf-8"))
        for event in data.get("events", []):
            if event.get("eventAction") == "registration":
                registered = datetime.fromisoformat(event["eventDate"].replace("Z", "+00:00"))
                age = (datetime.now(timezone.utc) - registered).days
    except Exception as error:
        print("Domain age lookup failed:", name, str(error)[:120], flush=True)
        age = None
    print("Domain age:", name, age, flush=True)
    domain_ages[name] = age
    return age


def expand_short_link(url):
    if os.getenv("PHISHGUARD_OFFLINE") == "1":
        return None
    address = url
    if address.startswith("http://"):
        address = address[len("http://"):]
    if address.startswith("https://"):
        address = address[len("https://"):]
    host = address.split("/")[0]
    path = address[len(host):]
    if path == "":
        path = "/"
    try:
        connection = http.client.HTTPSConnection(host, timeout=4)
        connection.request("HEAD", path, headers={"User-Agent": "PhishGuard/1.0"})
        response = connection.getresponse()
        target = response.getheader("Location")
        connection.close()
    except Exception as error:
        print("Short link expand failed:", url, str(error)[:120], flush=True)
        return None
    if target is None or target.startswith("/"):
        return None
    print("Short link:", url, "->", target, flush=True)
    return target


def check_url(url):
    domain = get_domain(url)
    score = 0
    reasons = []

    if is_ip_address(domain):
        score = score + 40
        reasons.append("اللينك رقم IP بدل اسم موقع (" + domain + ")")

    if domain in SHORTENERS:
        score = score + 40
        reasons.append("لينك مختصر بيخبي الموقع الحقيقي (" + domain + ")")

    ending = domain.split(".")[-1]
    if ending in SUSPICIOUS_TLDS:
        score = score + 25
        reasons.append("امتداد الموقع مشبوه (." + ending + ")")

    brand = lookalike_brand(domain)
    if brand is not None:
        score = score + 50
        reasons.append("الموقع بيقلّد " + brand + " بس مش الموقع الرسمي (" + domain + ")")

    if not is_known_official_domain(domain):
        words_found = []
        for word in SUSPICIOUS_WORDS:
            if word in url.lower():
                words_found.append(word)
        if len(words_found) > 0:
            score = score + 15
            reasons.append("اللينك فيه كلمات مشبوهة: " + ", ".join(words_found[:3]))

    if domain.count("-") >= 2 or domain.count(".") >= 4:
        score = score + 10
        reasons.append("اسم الموقع طويل ومعقد بشكل غريب (" + domain + ")")

    if url.lower().startswith("http://"):
        score = score + 5
        reasons.append("اللينك مش مؤمّن (http مش https)")

    if domain not in SHORTENERS and not is_known_official_domain(domain):
        age = domain_age_days(domain)
        if age is not None and age < 30:
            score = score + 40
            reasons.append("الموقع متسجل من " + str(age) + " يوم بس (مواقع النصب بتبقى جديدة)")
        elif age is not None and age < 180:
            score = score + 25
            reasons.append("الموقع جديد، متسجل من حوالي " + str(age // 30) + " شهور بس")
        elif age is not None:
            reasons.append("الموقع متسجل من " + str(age // 365) + " سنة، وده بيطمّن شوية")

    if score > 100:
        score = 100
    return score, reasons


FREE_EMAIL_DOMAINS = ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com",
                      "icloud.com", "mail.ru", "proton.me"]
BANK_WORDS = ["bank", "بنك", "البنك"]


def brands_mentioned(text):
    clean_text = normalize(text)
    found = []
    for brand in BRANDS:
        for keyword in brand["keywords"]:
            if contains_keyword(clean_text, normalize(keyword)):
                found.append(brand)
                break
    return found


def only_digits(text):
    result = ""
    for ch in text:
        if ch.isdigit() or ch == "+":
            result = result + ch
    return result


def is_egyptian_number(number):
    for start in ["+20", "0020"]:
        if number.startswith(start):
            number = "0" + number[len(start):]
    return number.startswith("0")


def check_sender(sender, message):
    sender_lower = sender.strip().lower()
    all_text = message + " " + sender
    claimed_brands = brands_mentioned(all_text)

    claims_company = len(claimed_brands) > 0
    for word in BANK_WORDS:
        if word in normalize(all_text):
            claims_company = True

    brand_names = []
    for brand in claimed_brands:
        brand_names.append(brand["name"])
    names = ", ".join(brand_names)
    if names == "":
        names = "بنك/شركة"

    score = 0
    reasons = []
    number = only_digits(sender_lower)

    if "@" in sender_lower:
        domain = sender_lower.split("@")[-1].strip("<>() ")
        fake_brand = lookalike_brand(domain)
        if domain in FREE_EMAIL_DOMAINS and claims_company:
            score = score + 70
            reasons.append("الرسالة بتقول إنها من " + names + " بس جاية من إيميل مجاني (" + domain + ")")
        elif fake_brand is not None:
            score = score + 80
            reasons.append("إيميل المرسل بيقلّد " + fake_brand + " (" + domain + ")")
        elif len(claimed_brands) > 0:
            is_real = False
            for brand in claimed_brands:
                if is_official_domain(domain, brand):
                    is_real = True
            if not is_real:
                score = score + 50
                reasons.append("دومين الإيميل (" + domain + ") مش بتاع " + names)

    elif len(number.replace("+", "")) >= 8:
        if not is_egyptian_number(number):
            score = score + 30
            reasons.append("رقم دولي غريب (" + sender + ")")
        if claims_company:
            score = score + 60
            reasons.append("بيقول إنه " + names + " بس باعت من رقم موبايل عادي، والشركات بتبعت باسمها")

    else:
        is_known_name = False
        for brand in BRANDS:
            if sender_lower in brand["sender_ids"] or sender_lower in brand["keywords"]:
                is_known_name = True
        if not is_known_name:
            fake_brand = lookalike_brand(sender_lower.replace(" ", "") + ".x")
            if fake_brand is not None:
                score = score + 60
                reasons.append("اسم المرسل بيقلّد اسم " + fake_brand + " (" + sender + ")")

    if score > 100:
        score = 100
    return score, reasons


def hide_number(match):
    digits = only_digits(match.group()).replace("+", "")
    if len(digits) >= 12:
        return "****" + digits[-4:]
    return match.group()


def mask_sensitive(text):
    return re.sub(r"\b(?:\d[ -]?){12,19}\b", hide_number, text)
