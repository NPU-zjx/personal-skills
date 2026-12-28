"""运行: python -m unittest discover -s skills/technical-report-zh/tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_report import check  # noqa: E402

GOOD = """# 标题

峰值从 20.08 降到 14.34 GiB，慢 +0.4%，共 1,234 次，见 1.1 节和图 1。

## 1. 问题

### 1.1 现象

![曲线](图/a%20b.png)

*图 1. 曲线。*

```
[不检查](missing.md) 99.99
```
"""


class CheckReport(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "图").mkdir()
        (self.root / "图/a b.png").write_bytes(b"")
        (self.root / "on.json").write_text(json.dumps({"peak": 14.338, "s": [100.4, 100.4]}))
        (self.root / "off.csv").write_text("peak,s\n19.0,100\n20.079,100\n")
        (self.root / "count.jsonl").write_text('{"n": 1000}\n{"n": 234}\n')
        self.facts = [
            {"text": "14.34", "from": ["on.json#peak"]},
            {"text": "20.08", "op": "max", "from": ["off.csv#*.peak"]},
            {"text": "+0.4%", "op": "percent", "from": ["on.json#s.0", "off.csv#0.s"]},
            {"text": "1,234", "op": "sum", "from": ["count.jsonl#*.n"]},
        ]

    def run_check(self, text=GOOD, facts=None):
        (self.root / "r.md").write_text(text, encoding="utf-8")
        (self.root / "facts.json").write_text(json.dumps(self.facts if facts is None else facts), encoding="utf-8")
        return check(self.root / "r.md", self.root / "facts.json")

    def assert_error(self, part, **kwargs):
        errors, _ = self.run_check(**kwargs)
        self.assertTrue(any(part in e for e in errors), errors)

    def test_good_report_is_clean(self):
        self.assertEqual(self.run_check(), ([], []))

    def test_numbers_without_spaces_or_sign(self):
        tight = GOOD.replace("从 20.08 降到 14.34 GiB，慢 +0.4%", "从20.08降到14.34GiB，慢0.4%")
        self.assertEqual(self.run_check(tight), ([], []))
        _, notes = self.run_check(tight + "\n另有3.3秒。\n")
        self.assertTrue(any("3.3" in n for n in notes), notes)

    def test_wrong_number(self):
        self.assert_error("按记录算出 14.338", text=GOOD.replace("14.34", "14.43"), facts=[{"text": "14.43", "from": ["on.json#peak"]}])

    def test_fact_missing_from_report(self):
        self.assert_error("报告中没有出现", text=GOOD.replace("14.34", "14.43"))

    def test_unreadable_source(self):
        self.assert_error("无法核对", facts=[{"text": "14.34", "from": ["on.json#nope"]}])

    def test_star_skips_rows_without_the_field(self):
        (self.root / "count.jsonl").write_text('{"n": 1000}\n{"start": 1}\n{"n": 234}\n')
        self.assertEqual(self.run_check(), ([], []))
        self.assert_error("无法核对", facts=[{"text": "1,234", "op": "sum", "from": ["count.jsonl#*.typo"]}])

    def test_broken_and_spaced_links(self):
        self.assert_error("文件不存在", text=GOOD + "\n[记录](no.md)\n")
        self.assert_error("链接含空格", text=GOOD.replace("a%20b", "a b"))

    def test_figure_numbers(self):
        self.assert_error("图号不连续", text=GOOD.replace("*图 1.", "*图 2."))

    def test_notes(self):
        (self.root / "图/old.png").write_bytes(b"")
        errors, notes = self.run_check(GOOD.replace("1.1 节和图 1", "7.1 节") + "\n另有 3.3 秒。\n")
        self.assertEqual(errors, [])
        for part in ("没有提到图 1", "第 7.1 节", "old.png", "3.3"):
            self.assertTrue(any(part in n for n in notes), (part, notes))


if __name__ == "__main__":
    unittest.main()
