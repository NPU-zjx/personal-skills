"""核对 Markdown 报告：链接、图片、图号、章节引用，以及事实表中的数字。

用法: python check_report.py 报告.md [--facts facts.json]
只读取文件，不修改报告。发现错误时退出码为 1，提醒不影响退出码。
"""
import argparse
import csv
import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

NUMBER = re.compile(r"(?<![A-Za-z0-9_.])[+\-−]?\d[\d,]*(?:\.\d+)?%?")
LINK = re.compile(r"(!?)\[([^\]]*)\]\((<[^>]+>|(?:[^()]|\([^()]*\))+)\)")
CAPTION = re.compile(r"^\W*图\s*(\d+)\s*[.．:：]")
OPS = {
    "value": (lambda v: v[0], 1), "diff": (lambda v: v[0] - v[1], 2),
    "percent": (lambda v: (v[0] / v[1] - 1) * 100, 2), "ratio": (lambda v: v[0] / v[1], 2),
    "mean": (lambda v: sum(v) / len(v), None), "sum": (sum, None), "max": (max, None), "min": (min, None),
}


def same(token):
    """统一写法: 减号的两种字符视为相同，忽略正号。"""
    return token.replace("−", "-").lstrip("+")


def blank(match):
    return re.sub(r"[^\n]", " ", match[0])


def prose(text):
    """去掉代码，保留行号。"""
    text = re.sub(r"^(```|~~~).*?^\1[^\n]*$", blank, text, flags=re.S | re.M)
    return re.sub(r"`[^`\n]+`", blank, text)


def parse(text):
    """返回 (数值, 小数位数)。"""
    found = NUMBER.search(text)
    if not found:
        raise ValueError(f"没有数字: {text}")
    raw = found[0].rstrip("%").replace(",", "").replace("−", "-")
    return float(raw), len(raw.partition(".")[2])


@lru_cache(maxsize=None)
def load(path):
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def pick(data, key):
    """按 a.0.b 取值，* 展开全部元素。展开后跳过没有该字段的元素，因为日志各行的字段常常不同。"""
    nodes, expanded = [data], False
    for part in filter(None, key.split(".")):
        step = []
        for node in nodes:
            if part == "*":
                step += node.values() if isinstance(node, dict) else node
            elif expanded and isinstance(node, dict) and part not in node:
                continue
            else:
                step.append(node[int(part)] if isinstance(node, list) else node[part])
        nodes, expanded = step, expanded or part == "*"
    return [float(node) for node in nodes]


def check_facts(body, facts_path):
    errors, covered = [], set()
    present = {same(found[0]) for found in NUMBER.finditer(body)}
    for fact in json.loads(facts_path.read_text(encoding="utf-8-sig")):
        text = str(fact["text"])
        try:
            claim, digits = parse(text)
            token = same(NUMBER.search(text)[0])
            values = []
            for source in fact["from"]:
                name, _, key = source.rpartition("#") if "#" in source else (source, "", "")
                values += pick(load(facts_path.parent / name), key)
            function, needed = OPS[fact.get("op", "value")]
            if not values or (needed and len(values) != needed):
                raise ValueError(f"取到 {len(values)} 个值，应为 {needed or '至少 1'} 个")
            actual = function(values) * fact.get("scale", 1)
        except (OSError, ValueError, LookupError, TypeError, ZeroDivisionError) as exc:
            errors.append(f"数字 {text}: 无法核对，{type(exc).__name__}: {exc}")
            continue
        if token not in present:
            errors.append(f"数字 {text}: 报告中没有出现")
        if abs(actual - claim) > 0.5 * 10 ** -digits * (1 + 1e-6):
            errors.append(f"数字 {text}: 按记录算出 {actual:.6g}")
        covered.add(token)
    return errors, covered


def check(report, facts=None):
    text = report.read_text(encoding="utf-8-sig")
    body = prose(text)
    errors, notes, images = [], [], set()
    line_of = lambda position: body.count("\n", 0, position) + 1

    for found in LINK.finditer(body):
        target, where = found[3].strip(), f"第 {line_of(found.start())} 行"
        if target.startswith("<"):
            target = target[1:-1]
        else:
            target = re.sub(r"""\s+["'].*["']$""", "", target)
            if re.search(r"\s", target):
                errors.append(f"{where}: 链接含空格，请写成 %20 或用 <> 括起来: {target}")
        if target.startswith("#") or len(urlsplit(target).scheme) > 1:
            continue
        path = report.parent / unquote(target.split("#", 1)[0])
        if not path.exists():
            errors.append(f"{where}: 文件不存在: {target}")
        elif found[1]:
            images.add(path.resolve())
        if found[1] and not found[2].strip():
            notes.append(f"{where}: 图片没有替代文字: {target}")

    lines = body.splitlines()
    captions = [int(m[1]) for m in map(CAPTION.match, lines) if m]
    if captions != list(range(1, len(captions) + 1)):
        errors.append(f"图号不连续: {captions}")
    rest = "\n".join(line for line in lines if not CAPTION.match(line))
    cited = {int(n) for n in re.findall(r"图\s*(\d+)", rest)}
    for first, last in re.findall(r"图\s*(\d+)\s*[～~\-–—]\s*(\d+)", rest):
        cited.update(range(int(first), int(last) + 1))
    notes += [f"正文没有提到图 {n}" for n in captions if n not in cited]
    notes += [f"正文提到图 {n}，但没有这张图" for n in sorted(cited - set(captions))]

    sections = set(re.findall(r"^#+\s+(\d+(?:\.\d+)*)", body, re.M))
    for number in sorted(set(re.findall(r"(\d+(?:\.\d+)*)\s*节", body)) - sections):
        notes.append(f"提到第 {number} 节，但没有这一节")
    for folder in sorted({path.parent for path in images}):
        if folder != report.parent.resolve():
            for extra in sorted(p for p in folder.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg"}):
                if extra.resolve() not in images:
                    notes.append(f"图片没有被使用: {extra.name}")

    if facts:
        bad, covered = check_facts(body, facts)
        errors += bad
        plain = LINK.sub(blank, body)
        plain = re.sub(r"^#+\s+[\d.]+", blank, plain, flags=re.M)
        plain = re.sub(r"\d+(?:\.\d+)*\s*节", blank, plain)
        left = {}
        for index, line in enumerate(plain.splitlines(), 1):
            for found in NUMBER.finditer(line):
                if re.search(r"[.,]\d|%", found[0]) and same(found[0]) not in covered:
                    left.setdefault(found[0], index)
        if left:
            notes.append(f"{len(left)} 个数字没有登记来源（括号内为首次出现的行）: " + "、".join(f"{n}({i})" for n, i in left.items()))
    return errors, notes


def main():
    parser = argparse.ArgumentParser(description="核对 Markdown 技术报告")
    parser.add_argument("report", type=Path)
    parser.add_argument("--facts", type=Path, help="事实表 JSON，来源路径相对该文件")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    errors, notes = check(args.report, args.facts)
    for title, items in (("错误", errors), ("提醒", notes)):
        for item in items:
            print(f"[{title}] {item}")
    print(f"{'未通过' if errors else '通过'}: {len(errors)} 个错误，{len(notes)} 条提醒。口径和因果仍需人工核对。")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
