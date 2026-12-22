import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from briefing import load  # noqa: E402
from build import build_site, render_archive, render_day  # noqa: E402

SAMPLE = ROOT / "tests" / "fixtures" / "sample.json"


def sample(date="2026-12-22"):
    d = copy.deepcopy(load(SAMPLE))
    d["date"] = date
    return d


def write(root: Path, data: dict):
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "data" / f"{data['date']}.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")


class RenderDayTest(unittest.TestCase):
    def render(self, d, prev=None, nxt=None):
        return render_day(d, prev, nxt, "")

    def test_render_contains_all_topics(self):
        out = self.render(sample())
        for i in range(1, 6):
            self.assertIn(f"샘플 주제 {i}", out)
        for label in ("사실관계", "시각 비교", "분석", "왜 중요한가"):
            self.assertIn(label, out)

    def test_escapes_html(self):
        d = sample()
        d["topics"][0]["title"] = 'A<b>&"B'
        out = self.render(d)
        self.assertIn("A&lt;b&gt;&amp;", out)
        self.assertNotIn("A<b>", out)

    def test_missing_perspective_omitted(self):
        d = sample()
        for t in d["topics"]:
            del t["perspectives"]["foreign"]
        out = self.render(d)
        self.assertNotIn('class="persp-label">해외', out)

    def test_blindspot_badge(self):
        d = sample()
        del d["topics"][0]["perspectives"]["foreign"]
        self.assertIn("해외 언론 보도 없음", self.render(d))

    def test_lopsided_badge(self):
        d = sample()
        del d["topics"][0]["perspectives"]["progressive"]
        self.assertIn("편중 보도", self.render(d))

    def test_order_rotates(self):
        even = self.render(sample("2026-12-22"))
        odd = self.render(sample("2026-12-23"))
        lab_c, lab_p = 'class="persp-label">보수', 'class="persp-label">진보'
        self.assertLess(even.index(lab_c), even.index(lab_p))
        self.assertLess(odd.index(lab_p), odd.index(lab_c))

    def test_first_day_no_prev_link(self):
        out = self.render(sample())
        self.assertNotIn("← 이전", out)
        self.assertNotIn("다음 →", out)

    def test_prev_link_present(self):
        out = render_day(sample(), "2026-12-21", None, "")
        self.assertIn("archive/2026-12-21.html", out)

    def test_footer_explains_blindspot(self):
        self.assertIn("찾지 못했다는 뜻", self.render(sample()))

    def test_source_links_open_safely(self):
        out = self.render(sample())
        self.assertIn('rel="noopener"', out)


class ArchiveTest(unittest.TestCase):
    def test_archive_latest_first(self):
        out = render_archive(["2026-12-21", "2026-12-22"])
        self.assertLess(out.index("2026-12-22"), out.index("2026-12-21"))


class BuildSiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_rerun_no_duplicates(self):
        write(self.root, sample())
        build_site(self.root)
        build_site(self.root)
        idx = (self.root / "archive" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(idx.count('href="2026-12-22.html"'), 1)

    def test_index_is_latest(self):
        write(self.root, sample("2026-12-21"))
        write(self.root, sample("2026-12-22"))
        build_site(self.root)
        idx = (self.root / "index.html").read_text(encoding="utf-8")
        self.assertIn("2026년 12월 22일", idx)
        self.assertTrue((self.root / "archive" / "2026-12-21.html").exists())

    def test_invalid_data_writes_nothing(self):
        bad = sample()
        bad["topics"] = []
        write(self.root, bad)
        with self.assertRaises(SystemExit):
            build_site(self.root)
        self.assertFalse((self.root / "index.html").exists())

    def test_bad_new_day_leaves_old_pages_untouched(self):
        write(self.root, sample("2026-12-21"))
        build_site(self.root)
        before = (self.root / "archive" / "2026-12-21.html").read_text(encoding="utf-8")
        bad = sample("2026-12-22")
        bad["topics"][0]["watch"] = None
        write(self.root, bad)
        with self.assertRaises(SystemExit):
            build_site(self.root)
        after = (self.root / "archive" / "2026-12-21.html").read_text(encoding="utf-8")
        self.assertEqual(before, after)

    def test_href_escaped(self):
        d = sample()
        d["topics"][0]["perspectives"]["wire"]["sources"][0]["url"] = 'https://x.com/a?b=1&c="d'
        out = render_day(d, None, None, "")
        self.assertIn('href="https://x.com/a?b=1&amp;c=&quot;d"', out)

    def test_filename_date_mismatch_fails(self):
        d = sample("2026-12-22")
        write(self.root, d)
        (self.root / "data" / "2026-12-22.json").rename(self.root / "data" / "2026-12-20.json")
        with self.assertRaises(SystemExit):
            build_site(self.root)


if __name__ == "__main__":
    unittest.main()
