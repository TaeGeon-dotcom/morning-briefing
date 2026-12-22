import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from briefing import load, validate  # noqa: E402

SAMPLE = ROOT / "tests" / "fixtures" / "sample.json"


def sample():
    return copy.deepcopy(load(SAMPLE))


class ValidateTest(unittest.TestCase):
    def test_sample_is_valid(self):
        self.assertEqual(validate(sample()), [])

    def test_too_few_topics(self):
        d = sample()
        d["topics"] = d["topics"][:2]
        errors = validate(d)
        self.assertTrue(any("주제" in e for e in errors), errors)

    def test_bad_date(self):
        d = sample()
        d["date"] = "2026/12/23"
        self.assertTrue(validate(d))

    def test_unknown_perspective_key(self):
        d = sample()
        d["topics"][0]["perspectives"]["left"] = d["topics"][0]["perspectives"].pop("progressive")
        self.assertTrue(validate(d))

    def test_single_perspective(self):
        d = sample()
        p = d["topics"][0]["perspectives"]
        d["topics"][0]["perspectives"] = {"wire": p["wire"]}
        self.assertTrue(validate(d))

    def test_non_http_url(self):
        d = sample()
        d["topics"][1]["perspectives"]["wire"]["sources"][0]["url"] = "javascript:alert(1)"
        errors = validate(d)
        self.assertTrue(any("주제 2" in e for e in errors), errors)

    def test_missing_facts(self):
        d = sample()
        d["topics"][0]["facts"] = []
        self.assertTrue(validate(d))

    def test_missing_why_it_matters(self):
        d = sample()
        del d["topics"][0]["why_it_matters"]
        self.assertTrue(validate(d))

    def test_null_watch_rejected(self):
        d = sample()
        d["topics"][0]["watch"] = None
        self.assertTrue(validate(d))

    def test_non_list_points_rejected(self):
        d = sample()
        d["topics"][0]["perspectives"]["conservative"]["points"] = 3
        self.assertTrue(validate(d))

    def test_string_points_rejected(self):
        d = sample()
        d["topics"][0]["perspectives"]["conservative"]["points"] = "ab"
        self.assertTrue(validate(d))

    def test_non_string_fact_item_rejected(self):
        d = sample()
        d["topics"][0]["facts"] = ["ok", {"x": 1}]
        self.assertTrue(validate(d))

    def test_calendar_invalid_date_rejected(self):
        d = sample()
        d["date"] = "2026-02-30"
        self.assertTrue(validate(d))

    def test_null_perspective_message_says_omit(self):
        d = sample()
        d["topics"][0]["perspectives"]["foreign"] = None
        self.assertTrue(any("생략" in e for e in validate(d)), validate(d))


if __name__ == "__main__":
    unittest.main()
