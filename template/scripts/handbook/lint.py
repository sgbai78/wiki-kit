#!/usr/bin/env python3
"""핸드북(docs/handbook) 검사.

  python3 scripts/handbook/lint.py

오류(ERROR)가 있으면 종료 코드 1. 경고(WARN)는 참고용.
표준 라이브러리만 사용한다.
"""
import collections
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import list_files, load_config  # noqa: E402
from toc import is_current, toc_path  # noqa: E402

LINK = re.compile(r"!?\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1", re.S | re.M)
FOOTNOTE_REF = re.compile(r"\[\^([\w-]+)\](?!:)")
FOOTNOTE_DEF = re.compile(r"^\[\^([\w-]+)\]: (.*)$", re.M)
# _style.md 1.7: 절차와 상황 안내 절은 한 문서에만 둔다.
OWNED_HEADING = re.compile(r"^#{2,4} (.+(방법|때))\s*$")


def frontmatter(text):
    if not text.startswith("---"):
        return None, text
    end = text.find("\n---", 3)
    if end == -1:
        return None, text
    fm = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip()
    return fm, text[end + 4:]


def links_in(body):
    body = FENCE.sub("", body)
    body = re.sub(r"`[^`\n]*`", "", body)
    for m in LINK.finditer(body):
        target = m.group(2)
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            continue
        yield m.group(0).startswith("!"), target.split("#")[0]


def footnote_problems(text):
    body = re.sub(r"`[^`\n]*`", "", FENCE.sub("", text))
    refs = set(FOOTNOTE_REF.findall(body))
    defs = [label for label, _ in FOOTNOTE_DEF.findall(body)]
    out = [f"[^{x}] 정의 없음" for x in sorted(refs - set(defs))]
    out += [f"[^{x}] 쓰이지 않음" for x in sorted(set(defs) - refs)]
    out += [f"[^{x}] 정의 중복" for x in sorted({d for d in defs if defs.count(d) > 1})]
    return out


def sections(body):
    parts = re.split(r"^(#{2,4} .*)$", body, flags=re.M)
    return list(zip(parts[1::2], parts[2::2]))


def md_files(root):
    out = []
    for f in glob.glob(f"{root}/**/*.md", recursive=True):
        f = f.replace(os.sep, "/")
        if any(p.startswith("_") for p in f[len(root) + 1:].split("/")):
            continue
        out.append(f)
    return sorted(out)


def planned_archive_paths(cfg):
    """승인 전에는 아카이브 파일이 아직 없다. 계획된 경로로 가는 링크는 깨진 것으로 보지 않는다."""
    plan = os.path.join(cfg["handbook"], "_archive-plan.json")
    if not os.path.exists(plan):
        return set()
    with open(plan, encoding="utf-8") as fh:
        items = json.load(fh).get("items", {})
    return {os.path.normpath(i["link"]).replace(os.sep, "/") for i in items.values() if i.get("link")}


class Report:
    def __init__(self, name):
        self.name, self.errors, self.warns, self.info = name, [], [], []

    def err(self, f, msg):
        self.errors.append(f"{f}: {msg}")

    def warn(self, f, msg):
        self.warns.append(f"{f}: {msg}")

    def show(self):
        print(f"\n== {self.name} ==")
        for line in self.info:
            print(f"  {line}")
        for label, items in (("ERROR", self.errors), ("WARN", self.warns)):
            if items:
                print(f"  {label} {len(items)}건")
                for x in items:
                    print(f"    - {x}")
        if not self.errors and not self.warns:
            print("  문제 없음")


def lint_handbook(cfg):
    root = cfg["handbook"]
    rep = Report(f"핸드북 ({root})")
    files = md_files(root)
    home = f"{root}/README.md"
    articles = [f for f in files if f != home]
    rep.info.append(f"문서 {len(articles)}개")
    if not articles:
        rep.info.append("아직 비어 있음 (/handbook init 으로 생성)")
        return rep
    if not os.path.exists(home):
        rep.err(root, "README.md (대문) 없음")
    planned = planned_archive_paths(cfg)
    inbound = collections.Counter()
    owners = collections.defaultdict(list)
    diagrams = images = 0
    for f in files:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        fm, body = frontmatter(text)
        for is_img, target in links_in(body):
            if not target:
                continue
            path = os.path.normpath(os.path.join(os.path.dirname(f), target)).replace(os.sep, "/")
            if not os.path.exists(path) and path not in planned:
                rep.err(f, f"{'이미지' if is_img else '링크'} 대상 없음 → {target}")
            elif not is_img:
                inbound[path] += 1
        for problem in footnote_problems(body):
            rep.err(f, f"각주 {problem}")
        diagrams += body.count("```mermaid")
        images += len(re.findall(r"!\[[^\]]*\]\(", body))
        if f == home:
            continue
        if fm is None:
            rep.err(f, "frontmatter 없음")
            continue
        for key in ("title", "category", "summary", "updated"):
            if not fm.get(key):
                rep.err(f, f"frontmatter '{key}' 없음")
        if "## 출처" not in body and fm.get("category") != "분류" and f != f"{root}/용어집.md":
            rep.warn(f, "'## 출처' 섹션 없음")
        if re.search(r"^## 역사\s*$", body, re.M):
            rep.warn(f, "'## 역사' 섹션: 이전 동작은 주의 사항으로, 이유는 결정기록으로 옮길 것 (_style.md 8장)")
        if len(text.encode()) > 40_000:
            rep.warn(f, f"{len(text.encode()) // 1000}KB: 하위 문서로 나눌 것")
        if "TODO(사람)" in body:
            rep.info.append(f"사람 작업 필요: {f}")
        for heading, section in sections(FENCE.sub("", body)):
            m = OWNED_HEADING.match(heading)
            pointer = len(section.strip().splitlines()) <= 3 and re.search(r"\]\([^)]*\.md", section)
            if m and not pointer:
                owners[m.group(1).strip()].append(f)
    for heading, fs in sorted(owners.items()):
        if len(set(fs)) > 1:
            rep.warn(", ".join(sorted(set(fs))), f"같은 절 '{heading}': 한 문서에만 두고 나머지는 링크할 것")
    for f in articles:
        if inbound[f] == 0:
            rep.warn(f, "어디에서도 링크되지 않음 (고아 문서)")
    if not is_current(cfg):
        rep.err(toc_path(cfg), "목차가 최신이 아님 → python3 scripts/handbook/toc.py")
    rep.info.append(f"다이어그램 {diagrams}개, 이미지 {images}개")
    return rep


def print_kit(cfg):
    manifest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit-manifest.json")
    restyle = os.path.join(cfg["handbook"], "_restyle.json")
    version = json.load(open(manifest, encoding="utf-8"))["version"] if os.path.exists(manifest) else "?"
    pending = json.load(open(restyle, encoding="utf-8"))["pending"] if os.path.exists(restyle) else []
    print(f"\n== 키트 ==\n  설치된 버전 v{version}")
    if pending:
        print(f"  이미 쓴 문서에 적용하지 않은 작성 규칙: {', '.join(pending)} → /handbook restyle")


def main():
    cfg = load_config()
    rep = lint_handbook(cfg)
    rep.show()
    inbox = list_files(cfg, "inbox")
    print(f"\n== inbox ==\n  반영 안 된 메모 {len(inbox)}개" + (" → /handbook absorb" if inbox else ""))
    if os.path.exists(os.path.join(cfg["handbook"], "_archive-plan.json")):
        print("  진행 중인 아카이브 계획이 있음 (_archive-plan.json): absorb/init 이 중간에 멈췄을 수 있다")
    print_kit(cfg)
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
