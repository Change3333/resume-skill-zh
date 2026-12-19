"""Run from the repository root with python -m unittest discover -s tests."""
import contextlib
import io
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "resume-zh"
sys.path.insert(0, str(SKILL / "scripts"))
import render_resume as resume  # noqa: E402

SAMPLE = (SKILL / "assets" / "sample.md").read_text(encoding="utf-8")
SHORT = "# 匿名\n> 软件工程师\n## 教育背景\n### 示例大学 · 本科 | 2022.09 – 2026.06\n"


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.values = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "a":
            self.links.append(dict(attrs)["href"])

    def handle_data(self, data):
        self.values.append(data)


def elements(source):
    html, warnings = resume.render(source)
    parser = Elements()
    parser.feed(html)
    parser.close()
    return parser, warnings


class Structure(unittest.TestCase):
    def test_sample_has_no_unrequested_network_resources(self):
        parsed, warnings = elements(SAMPLE)
        self.assertFalse(warnings)
        self.assertFalse(set(parsed.tags) & {"img", "script", "link", "iframe", "object"})
        self.assertEqual(parsed.tags.count("h1"), 1)
        self.assertEqual(parsed.tags.count("h2"), SAMPLE.count("\n## "))
        self.assertEqual(parsed.tags.count("li"), SAMPLE.count("\n- "))
        self.assertFalse(parsed.links)
        css = resume.STYLESHEET.read_text(encoding="utf-8")
        self.assertNotRegex(css.lower(), r"@import|url\s*\(")

    def test_source_order_and_values_survive(self):
        source = "# 示例\n> 目标\n联系 · 方式\n## 项目\n### 端到端测试 | 2023/11–2024/01\n"
        source += "- **离线** 87/120 → 109/120\n- 只在内测环境运行\n同一批文件\n"
        doc, _ = elements(source)
        parts = [v.strip() for v in doc.values if v.strip()]
        start = parts.index("示例")
        self.assertEqual(parts[start:], ["示例", "目标", "联系 · 方式", "项目", "端到端测试",
                                        "2023/11–2024/01", "离线", "87/120 → 109/120",
                                        "只在内测环境运行", "同一批文件"])

    def test_standalone_education_and_bom(self):
        parsed, warnings = elements("\ufeff" + SHORT.replace("\n", "\r\n"))
        self.assertFalse(warnings)
        self.assertIn("示例大学 · 本科", parsed.values)

    def test_no_html_execution(self):
        doc, _ = elements('# </title><script>X</script>\n## 项目\n- <img src=x onerror="Y"> & 2 < 3')
        self.assertNotIn("script", doc.tags)
        self.assertNotIn("img", doc.tags)
        self.assertIn('<img src=x onerror="Y"> & 2 < 3', doc.values)

    def test_https_links_preserve_arguments(self):
        url = "https://example.org/project?a=1&b=2"
        doc, _ = elements(SHORT + f"- [作品]({url})")
        self.assertEqual(doc.links, [url])

    def test_unsupported_urls_do_not_become_links(self):
        for url in ["file:///secret", "javascript:x", "http://example.org",
                    "https://name:pass@example.org", "https://[::1", "https://"]:
            with self.subTest(url=url), self.assertRaises(resume.FormatError):
                resume.render(SHORT + f"- [点击]({url})")

    def test_bad_structure(self):
        for draft in ["", "没有姓名", "# A", "# A\n## 空栏", "# A\n### 独立标题",
                      "# A\n## 重复空栏\n## 下栏\n正文", SHORT + "# B", SHORT + "> 岗位",
                      "# A\n- 项目", SHORT + "![图片](https://example.org/a.png)"]:
            with self.subTest(draft=draft), self.assertRaises(resume.FormatError):
                resume.render(draft)

    def test_reversed_or_invalid_month(self):
        for date in ["2024.09 - 2024.06", "2025-01 至 2024-12", "2024/00",
                     "2024年13月", "2023年9月 – 2022年9月"]:
            with self.subTest(date=date), self.assertRaises(resume.FormatError):
                resume.render(SHORT + "### 项目 | " + date)

    def test_dates_in_order_and_ongoing(self):
        for date in ["2022.09 至今", "2025-07 – 2025-07", "2024年1月 至 2024年12月"]:
            with self.subTest(date=date):
                _, warnings = resume.render(SHORT + "### 其他实践 | " + date)
                self.assertFalse(warnings)

    def test_placeholder_and_duplicate_heading_warn_without_echo(self):
        _, warnings = resume.render(SHORT + "## 教育背景\n- 【待核实】保密草案\n")
        self.assertEqual(len(warnings), 2)
        self.assertNotIn("保密草案", str(warnings))


class CommandLine(unittest.TestCase):
    def run_cli(self, *args):
        log = io.StringIO()
        with contextlib.redirect_stderr(log), contextlib.redirect_stdout(log):
            result = resume.main(list(map(str, args)))
        return result, log.getvalue()

    def test_check_does_not_write(self):
        with tempfile.TemporaryDirectory() as path:
            source = Path(path) / "简历 草稿.md"
            for text, expected in [(SHORT, 0), (SHORT + "- [待确认]", 1), ("错误", 2)]:
                source.write_text(text, encoding="utf-8")
                self.assertEqual(self.run_cli(source, "--check")[0], expected)
                self.assertEqual(list(Path(path).iterdir()), [source])

    def test_preexisting_output_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as path:
            source = Path(path) / "简历 草稿.md"
            output = source.with_suffix(".html")
            source.write_text(SHORT, encoding="utf-8-sig")
            self.assertEqual(self.run_cli(source, "-o", output)[0], 0)
            self.assertIn("软件工程师", output.read_text(encoding="utf-8"))
            output.write_bytes(b"kept")
            self.assertEqual(self.run_cli(source, "-o", output)[0], 2)
            self.assertEqual(output.read_bytes(), b"kept")

    def test_invalid_format_writes_nothing(self):
        with tempfile.TemporaryDirectory() as path:
            source = Path(path) / "input.md"
            source.write_text(SHORT, encoding="utf-8")
            self.assertEqual(self.run_cli(source, "-o", Path(path) / "cv.pdf")[0], 2)
            source.write_bytes(b"\xff\xfe")
            self.assertEqual(self.run_cli(source, "-o", Path(path) / "cv.html")[0], 2)
            self.assertEqual(list(Path(path).iterdir()), [source])


if __name__ == "__main__":
    unittest.main()
