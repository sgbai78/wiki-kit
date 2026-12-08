#!/usr/bin/env python3
"""위키 검사. 에이전트 위키(docs/wiki)와 사람 위키(docs/handbook)를 함께 점검한다.

  python3 scripts/wiki/lint.py            # 둘 다
  python3 scripts/wiki/lint.py wiki       # 에이전트 위키만
  python3 scripts/wiki/lint.py handbook   # 사람 위키만

오류(ERROR)가 있으면 종료 코드 1. 경고(WARN)는 참고용.
표준 라이브러리만 사용한다.
"""
import collections
import glob
import json
import os
import re
import sys

CONFIG = "docs/wiki/config.json"
LINK = re.compile(r"!?\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^(```|~~~).*?^\1", re.S | re.M)
SRC = re.compile(r"\[src:")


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


def md_files(root, skip_underscore=True, keep=()):
    out = []
    for f in glob.glob(f"{root}/**/*.md", recursive=True):
        f = f.replace(os.sep, "/")
        rel = f[len(root) + 1:]
        parts = rel.split("/")
        if skip_underscore and any(p.startswith("_") for p in parts) and rel not in keep:
            continue
        out.append(f)
    return sorted(out)


class Report:
    def __init__(self, name):
        self.name, self.errors, self.warns, self.info = name, [], [], []

    def err(self, f, msg):
        self.errors.append(f"{f}: {msg}")

    def warn(self, f, msg):
        self.warns.append(f"{f}: {msg}")

    def show(self, limit=15):
        print(f"\n== {self.name} ==")
        for line in self.info:
            print(f"  {line}")
        for label, items in (("ERROR", self.errors), ("WARN", self.warns)):
            if not items:
                continue
            print(f"  {label} {len(items)}건")
            for x in items[:limit]:
                print(f"    - {x}")
            if len(items) > limit:
                print(f"    ... 외 {len(items) - limit}건")
        if not self.errors and not self.warns:
            print("  문제 없음")


def check_links(rep, f, body, inbound):
    base = os.path.dirname(f)
    for is_img, target in links_in(body):
        if not target:
            continue
        path = os.path.normpath(os.path.join(base, target)).replace(os.sep, "/")
        if not os.path.exists(path):
            rep.err(f, f"{'이미지' if is_img else '링크'} 대상 없음 → {target}")
        elif not is_img:
            inbound[path] += 1


def lint_wiki(root):
    rep = Report(f"에이전트 위키 ({root})")
    keep = ("_index.md", "_conflicts.md")
    files = md_files(root, keep=keep)
    content = [f for f in files if not f.endswith(keep)]
    rep.info.append(f"파일 {len(content)}개")
    if not os.path.exists(f"{root}/_index.md"):
        rep.err(root, "_index.md 없음")
    inbound = collections.Counter()
    names = collections.defaultdict(list)
    index_text = ""
    if os.path.exists(f"{root}/_index.md"):
        with open(f"{root}/_index.md", encoding="utf-8") as fh:
            index_text = fh.read()
    for f in files:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        fm, body = frontmatter(text)
        check_links(rep, f, body, inbound)
        if f in content:
            if fm is None:
                rep.err(f, "frontmatter 없음")
                continue
            for key in ("type", "title", "updated"):
                if not fm.get(key):
                    rep.err(f, f"frontmatter '{key}' 없음")
            names[fm.get("title", "").lower()].append(f)
            for alias in re.findall(r"[^,\[\]\"']+", fm.get("aliases", "")):
                if alias.strip():
                    names[alias.strip().lower()].append(f)
            bullets = [l for l in FENCE.sub("", body).splitlines() if re.match(r"^\s*- ", l)]
            facts = [l for l in bullets if not LINK.search(l) or SRC.search(l)]
            missing = [l for l in facts if not SRC.search(l)]
            if facts and len(missing) > len(facts) / 2:
                rep.warn(f, f"출처 없는 항목 {len(missing)}/{len(facts)}")
            rel = os.path.relpath(f, root).replace(os.sep, "/")
            if rel not in index_text:
                rep.err(f, "_index.md 에 없음")
            if len(text.encode()) > 20_000:
                rep.warn(f, f"{len(text.encode()) // 1000}KB: 나눌 것 (20KB 권장 상한)")
    for name, fs in names.items():
        if name and len(set(fs)) > 1:
            rep.warn(", ".join(sorted(set(fs))), f"같은 이름/별칭 '{name}'")
    conflicts = 0
    for f in content:
        with open(f, encoding="utf-8") as fh:
            conflicts += fh.read().count("CONFLICT")
    rep.info.append(f"CONFLICT 표시 {conflicts}개 (→ _conflicts.md)")
    return rep


def lint_handbook(root):
    rep = Report(f"사람 위키 ({root})")
    files = md_files(root)
    home = f"{root}/README.md"
    articles = [f for f in files if f != home]
    rep.info.append(f"문서 {len(articles)}개")
    if not articles and not os.path.exists(home):
        rep.info.append("아직 비어 있음 (/handbook build 로 생성)")
        return rep
    if not os.path.exists(home):
        rep.err(root, "README.md (대문) 없음")
    inbound = collections.Counter()
    diagrams = images = 0
    for f in files:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        fm, body = frontmatter(text)
        check_links(rep, f, body, inbound)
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
        if "## 출처" not in body:
            rep.warn(f, "'## 출처' 섹션 없음")
        if len(text.encode()) > 40_000:
            rep.warn(f, f"{len(text.encode()) // 1000}KB: 하위 문서로 나눌 것")
        if "TODO(사람)" in body:
            rep.info.append(f"사람 작업 필요: {f}")
    for f in articles:
        if inbound[f] == 0:
            rep.warn(f, "어디에서도 링크되지 않음 (고아 문서)")
    rep.info.append(f"다이어그램 {diagrams}개, 이미지 {images}개")
    return rep


def main():
    with open(CONFIG, encoding="utf-8") as fh:
        cfg = json.load(fh)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    reports = []
    if which in ("all", "wiki") and os.path.isdir(cfg["agent_wiki"]):
        reports.append(lint_wiki(cfg["agent_wiki"]))
    if which in ("all", "handbook") and os.path.isdir(cfg["handbook"]):
        reports.append(lint_handbook(cfg["handbook"]))
    for r in reports:
        r.show()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from manifest import list_files
    inbox = list_files(cfg, "inbox") if cfg.get("inbox") else []
    plan = os.path.join(cfg["handbook"], "_archive-plan.json")
    print(f"\n== inbox ==\n  반영 안 된 메모 {len(inbox)}개" + (" → /handbook absorb" if inbox else ""))
    if os.path.exists(plan):
        print("  진행 중인 아카이브 계획이 있음 (_archive-plan.json): absorb/init 이 중간에 멈췄을 수 있다")
    sys.exit(1 if any(r.errors for r in reports) else 0)


if __name__ == "__main__":
    main()
