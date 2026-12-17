import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.pop("GEMINI_API_KEY", None)

from graph import analyze


def test_samples_get_expected_level():
    for file_name in os.listdir("samples"):
        with open(os.path.join("samples", file_name), encoding="utf-8") as f:
            sample = json.load(f)
        result = analyze(sample["text"], sample["sender"])
        assert result["final"]["level"] == sample["expected"], file_name


def test_url_agent_skipped_without_links():
    result = analyze("ازيك عامل ايه", "")
    assert "url_result" not in result
    assert result["final"]["level"] == "Safe"


def test_weights_add_up_to_one():
    result = analyze("ادخل على bit.ly/abc", "01012345678")
    total = sum(result["final"]["weights"].values())
    assert abs(total - 1) < 0.02


def test_no_false_alarms_on_safe_messages():
    with open("tests/test_set.json", encoding="utf-8") as f:
        test_set = json.load(f)
    for item in test_set:
        if item["label"] == "safe":
            assert analyze(item["text"], item["sender"])["final"]["level"] == "Safe", item["text"]
