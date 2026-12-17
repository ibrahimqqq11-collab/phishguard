import json
import os
import sys

sys.path.insert(0, os.getcwd())

from graph import analyze

file_name = "tests/test_set.json"
if len(sys.argv) > 1:
    file_name = sys.argv[1]

print("Test file:", file_name)
with open(file_name, encoding="utf-8") as f:
    test_set = json.load(f)

caught = 0
missed = 0
safe_ok = 0
false_alarms = 0
correct_by_language = {"ar": 0, "en": 0}
total_by_language = {"ar": 0, "en": 0}

for number, item in enumerate(test_set, start=1):
    final = analyze(item["text"], item["sender"])["final"]
    if final["level"] == "Safe":
        predicted = "safe"
    else:
        predicted = "scam"

    is_correct = predicted == item["label"]
    if item["label"] == "scam" and is_correct:
        caught = caught + 1
    elif item["label"] == "scam":
        missed = missed + 1
    elif is_correct:
        safe_ok = safe_ok + 1
    else:
        false_alarms = false_alarms + 1

    total_by_language[item["lang"]] = total_by_language[item["lang"]] + 1
    if is_correct:
        correct_by_language[item["lang"]] = correct_by_language[item["lang"]] + 1

    status = "OK" if is_correct else "WRONG"
    print(f"{number:2d} | {item['lang']} | {item['label']:4} | {final['level']:10} | {final['score']:3d} | {status:5} | {item['text'][:60]}")

total = len(test_set)
correct = caught + safe_ok
print()
print(f"Accuracy: {round(correct / total * 100)}%  ({correct}/{total})")
print(f"Scams caught: {caught}/{caught + missed}   Missed scams (false negatives): {missed}")
print(f"Safe correct: {safe_ok}/{safe_ok + false_alarms}   Safe wrongly flagged (false positives): {false_alarms}")
for lang in ["ar", "en"]:
    print(f"  {lang}: {correct_by_language[lang]}/{total_by_language[lang]} correct")
