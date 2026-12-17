# دليل Git للفريق (8 أفراد) 🧑‍🤝‍🧑

دليل بسيط لو أول مرة تستخدم Git و GitHub.

## الجزء 1: مرة واحدة بس (صاحب الـ repo)

1. **اعمل الـ repo:** ادخل على https://github.com/new، اكتب الاسم `phishguard`، اختار **Public**، ودوس **Create repository**.
2. **ضيف زمايلك:** من صفحة الـ repo: **Settings → Collaborators → Add people**، واكتب الـ username بتاع كل واحد من السبعة.
3. كل واحد هيوصله إيميل دعوة لازم **يقبله** (Accept invitation).
4. **احمي الـ main (اختياري بس مهم):** **Settings → Branches → Add branch ruleset**، اختار `main`، وفعّل **Require a pull request before merging**. كده محدش يقدر يرفع على `main` مباشرة.

## الجزء 2: مرة واحدة لكل فرد

1. نزّل Git من https://git-scm.com/downloads وسطّبه.
2. عرّف نفسك (مرة واحدة على جهازك):
   ```bash
   git config --global user.name "اسمك"
   git config --global user.email "الإيميل بتاع GitHub"
   ```
3. انسخ المشروع على جهازك (clone):
   ```bash
   git clone https://github.com/ibrahimqqq11-collab/phishguard.git
   cd phishguard
   ```
4. سطّب المكتبات وشغّل الموقع (شوف README).

## الجزء 3: الشغل اليومي

**القاعدة الذهبية: كل واحد يشتغل على branch بتاعه، ومحدش يشتغل على `main` مباشرة.**

```bash
# 1) قبل ما تبدأ: هات آخر نسخة
git checkout main
git pull

# 2) اعمل branch لمهمتك (اسم واضح)
git checkout -b url-agent-shorteners

# 3) اشتغل وعدّل في الملفات... وبعدين شوف إيه اللي اتغير
git status

# 4) جهّز التعديلات واحفظها بوصف واضح
git add tools.py
git commit -m "URL Agent: add more URL shorteners"

# 5) ارفع الـ branch على GitHub
git push -u origin url-agent-shorteners
```

6. ادخل على صفحة الـ repo، هتلاقي زرار أصفر **Compare & pull request**، دوس عليه، واكتب وصف بسيط لعملته، ودوس **Create pull request**.
7. **المراجع (شخص واحد متفق عليه، مثلًا الـ Team lead)** يفتح الـ Pull Request، يراجعه، ولو تمام يدوس **Merge pull request**.
8. بعد الـ merge، كل الفريق يعمل:
   ```bash
   git checkout main
   git pull
   ```

## قواعد بسيطة تمنع المشاكل (conflicts)

- كل واحد مسؤول عن ملف أو جزء (شوف جدول الأدوار في README). اتنين ميعدّلوش نفس الملف في نفس الوقت من غير ما يتكلموا.
- اعمل `git pull` على `main` **قبل** ما تعمل branch جديد.
- Pull Requests صغيرة ومتكررة أحسن من واحد ضخم في الآخر.
- **عمرك ما ترفع ملف `.env` أو أي API key.** الـ `.gitignore` بيمنعه، بس خلي بالك.
- لو حصل conflict: متقلقش. GitHub هيوريك الأسطر المتضاربة، اختار الصح، احذف علامات `<<<<<<<` و `=======` و `>>>>>>>`، وبعدين `git add` و `git commit`.

## أوامر سريعة

| الأمر | بيعمل إيه |
|---|---|
| `git status` | يوريك إيه اللي اتغير |
| `git pull` | يجيب آخر تحديثات من GitHub |
| `git add <file>` | يجهّز الملف للحفظ |
| `git commit -m "..."` | يحفظ نسخة بوصف |
| `git push` | يرفع على GitHub |
| `git checkout -b <name>` | يعمل branch جديد ويدخل عليه |
| `git checkout main` | يرجع للـ main |
| `git log --oneline` | يوريك تاريخ الـ commits |
