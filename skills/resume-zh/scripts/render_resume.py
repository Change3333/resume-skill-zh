#!/usr/bin/env python3
"""Turn the resume-zh Markdown subset into a self-contained A4 document."""
import argparse
import html
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

STYLESHEET = Path(__file__).resolve().parents[1] / "assets" / "resume.css"
TOKEN = re.compile(r"\*\*([^*\n]+)\*\*|\[([^\]\n]+)\]\(([^\s()]+)\)")
DATE = re.compile(r"(?<!\d)(\d{4})[./\-年](\d{1,2})(?:月)?(?!\d)")
PLACEHOLDER = re.compile(
    r"\[(?:待补充|待填|待核实|待确认|姓名|电话|邮箱|目标岗位|TODO)[^\]]*\]"
    r"|【(?:待补充|待填|待核实|待确认|姓名|电话|邮箱|目标岗位)[^】]*】"
    r"|(?<![A-Za-z])(?:TODO|TBD|XXX+)(?![A-Za-z])", re.I
)


class FormatError(ValueError):
    """Input cannot be mapped to the supported resume structure."""


def inline(text):
    """Escape all content except simple emphasis and explicit HTTPS links."""
    out = []
    pos = 0
    for match in TOKEN.finditer(text):
        out.append(html.escape(text[pos:match.start()]))
        bold, label, url = match.groups()
        if bold:
            out.append("<strong>" + html.escape(bold) + "</strong>")
        else:
            try:
                parsed = urlsplit(url)
                valid = (parsed.scheme == "https" and parsed.hostname
                         and not parsed.username and not parsed.password
                         and "\\" not in url and not re.search(r'["<>\x00-\x1f]', url))
            except ValueError:
                valid = False
            if not valid:
                raise FormatError("链接只支持有效的 HTTPS 地址，请检查链接格式。")
            out.append(f'<a href="{html.escape(url, quote=True)}" '
                       f'rel="noreferrer noopener">{html.escape(label)}</a>')
        pos = match.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)


def check_period(label, line_no):
    dates = [tuple(map(int, match)) for match in DATE.findall(label)]
    if any(not 1 <= month <= 12 for _, month in dates):
        raise FormatError(f"第 {line_no} 行的月份应为 1 到 12。")
    if len(dates) == 2 and dates[0] > dates[1]:
        raise FormatError(f"第 {line_no} 行的开始年月晚于结束年月。")


def parse_resume(source):
    """Return (name, HTML body, list of nonblocking diagnostics)."""
    lines = [(n, line.strip()) for n, line in
             enumerate(source.lstrip("\ufeff").splitlines(), 1) if line.strip()]
    if not lines or not lines[0][1].startswith("# "):
        raise FormatError("第一行请用 # 加空格和姓名。")
    name = lines[0][1][2:].strip()
    warnings = []
    header = ["<header>", f"<h1>{html.escape(name)}</h1>"]
    sections = []
    in_list = False
    has_role = False
    need_body = False
    seen = set()
    for n, line in lines:
        if PLACEHOLDER.search(line) or line in {"# 姓名", "> 目标岗位"}:
            warnings.append(f"第 {n} 行可能有未替换的占位符。")
    for n, line in lines[1:]:
        if line.startswith("## "):
            if need_body:
                raise FormatError(f"第 {n} 行之前的标题下缺少内容。")
            if in_list:
                sections.append("</ul>")
                in_list = False
            if sections:
                sections.append("</section>")
            title = line[3:].strip()
            if title in seen:
                warnings.append(f"第 {n} 行的栏目标题与前文重复。")
            seen.add(title)
            sections.extend(["<section>", f"<h2>{html.escape(title)}</h2>"])
            need_body = True
        elif line.startswith("> "):
            if sections or has_role:
                raise FormatError(f"第 {n} 行的岗位只可在第一栏之前出现一次。")
            has_role = True
            header.append(f'<p class="role">{html.escape(line[2:].strip())}</p>')
        elif line.startswith("### "):
            if not sections:
                raise FormatError(f"第 {n} 行的条目标题缺少所属栏目。")
            if in_list:
                sections.append("</ul>")
                in_list = False
            left, divider, right = line[4:].partition(" | ")
            suffix = ""
            if divider:
                check_period(right, n)
                suffix = f'<span class="period">{html.escape(right.strip())}</span>'
            sections.append(f'<h3><span>{inline(left.strip())}</span>{suffix}</h3>')
            # A school, degree and date may form a complete one-line entry.
            need_body = False
        elif line.startswith(("#", ">", "![", "```", "|", "* ", "+ ")) or line == "-":
            raise FormatError(f"第 {n} 行格式不受支持，请使用标题、普通段落或 - 列表。")
        elif line.startswith("- "):
            if not sections:
                raise FormatError(f"第 {n} 行列表前缺少 ## 栏目标题。")
            if not in_list:
                sections.append("<ul>")
                in_list = True
            sections.append(f"<li>{inline(line[2:].strip())}</li>")
            need_body = False
        elif not sections:
            header.append(f'<p class="contact">{inline(line)}</p>')
        else:
            if in_list:
                sections.append("</ul>")
                in_list = False
            sections.append(f"<p>{inline(line)}</p>")
            need_body = False
    if not sections or need_body:
        raise FormatError("请提供至少一个 ## 栏目，并为最后一个标题添加正文。")
    if in_list:
        sections.append("</ul>")
    return name, "\n".join(header + ["</header>"] + sections + ["</section>"]), warnings


def render(source):
    name, body, warnings = parse_resume(source)
    css = STYLESHEET.read_text(encoding="utf-8")
    document = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{html.escape(name)} · 简历</title>
<style>
{css}</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""
    return document, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description="将简历 Markdown 排为独立的 A4 HTML 文件。")
    parser.add_argument("source", type=Path, help="UTF-8 编码的 .md 源文件")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("-o", "--output", type=Path, help="新建 .html 文件，不覆盖已有文件")
    action.add_argument("--check", action="store_true", help="只检查格式，不写入文件")
    args = parser.parse_args(argv)
    try:
        if args.source.suffix.lower() != ".md":
            raise FormatError("输入文件需为 .md。")
        source = args.source.read_text(encoding="utf-8-sig")
        document, warnings = render(source)
        for warning in warnings:
            print(f"提醒：{warning}", file=sys.stderr)
        if args.check:
            if warnings:
                return 1
            print("格式检查通过。请另行核对事实及打印分页。")
            return 0
        if args.output.suffix.lower() != ".html":
            raise FormatError("输出文件需为 .html。")
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            output.write(document)
        print("已生成 HTML 预览。请打开文件检查排版。")
        return 0
    except FileExistsError:
        print("输出文件已存在，请改用新的文件名。", file=sys.stderr)
    except UnicodeError:
        print("无法读写文本，请确认输入文件为 UTF-8 编码。", file=sys.stderr)
    except FormatError as exc:
        print(f"格式错误：{exc}", file=sys.stderr)
    except OSError as exc:
        print(f"文件读写失败，请检查文件、目录和权限（{exc.errno}）。", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
