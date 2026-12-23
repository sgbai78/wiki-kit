#!/usr/bin/env python3
"""핸드북(docs/handbook) 검사.

  python3 scripts/handbook/lint.py

오류(ERROR)가 있으면 종료 코드 1. 경고(WARN)는 참고용.
표준 라이브러리만 사용한다.
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alerts import inline_alerts  # noqa: E402
from assets import build_plan  # noqa: E402
from config import list_files, load_config, md_files  # noqa: E402
from stale import find_stale  # noqa: E402
from toc import is_current, list_field, toc_path, unquote  # noqa: E402

LINK = re.compile(r"!?\[([^\]]*)\]\((<[^>\n]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1", re.S | re.M)
FOOTNOTE_REF = re.compile(r"\[\^([\w-]+)\](?!:)")
FOOTNOTE_DEF = re.compile(r"^\[\^([\w-]+)\]: (.*)$", re.M)
HEADING = re.compile(r"^#{1,6}[ \t]+(.+?)[ \t#]*$", re.M)
# _style.md 1.7: 절차와 상황 안내 절은 한 문서에만 둔다.
OWNED_HEADING = re.compile(r"^#{2,4} (.+(방법|문제))\s*$")
MAX_SUMMARY = 80
MAX_TAGS = 10
MAX_LEAD_SENTENCES = 3
MAX_SITUATIONS = 15
OPEN_QUESTION = re.compile(r"불일치|미확인|TODO\(사람\)|확인되지 않|확인하지 (?:못|않)|찾지 못|알 수 없|정해지지 않|검토 중")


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


def closing_quote(v):
    i = 1
    while i < len(v):
        if v[0] == '"' and v[i] == "\\":
            i += 2
            continue
        if v[i] == v[0]:
            if v[0] == "'" and v[i + 1:i + 2] == "'":
                i += 2
                continue
            return i
        i += 1
    return -1


def plain_problem(v, in_list):
    if not v:
        return None
    if v[0] in "\"'":
        end = closing_quote(v)
        if end == -1:
            return "따옴표가 닫히지 않음"
        rest = v[end + 1:].strip()
        return "닫는 따옴표 뒤에 글자가 있음" if rest and not rest.startswith("#") else None
    if v[0] in "[]{}&*!|>%@`," or v[:2] in ("- ", "? ", ": ") or v in ("-", "?", ":"):
        return f"값이 YAML 기호 '{v[0]}' 로 시작함"
    if re.search(r"\s#", v):
        return "' #' 뒤가 YAML 주석으로 잘림"
    if re.search(r":(\s|$)", v):
        return "':' 뒤에 공백이 있음 (YAML이 새 키로 읽음)"
    if in_list and re.search(r"[\[\]{}]", v):
        return "목록 항목 안에 괄호가 있음"
    return None


def frontmatter_problems(text):
    end = text.find("\n---", 3)
    out = []
    for line in text[3:end].splitlines()[1:]:
        if not line.strip() or line.lstrip().startswith("#") or line[0] in " \t":
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$", line)
        if not m:
            out.append(f"'{line[:30]}' 줄이 'key: value' 형식이 아님")
            continue
        key, v = m.group(1), (m.group(2) or "").strip()
        if v.startswith("["):
            close = v.find("]")
            rest = v[close + 1:].strip() if close != -1 else ""
            problem = "목록의 ']' 가 없음" if close == -1 else (
                "']' 뒤에 글자가 있음" if rest and not rest.startswith("#") else None)
            items = v[1:close].split(",") if close != -1 else []
            problem = problem or next((p for p in (plain_problem(x.strip(), True) for x in items) if p), None)
        else:
            problem = plain_problem(v, False)
        if problem:
            out.append(f"frontmatter '{key}': {problem} → 문제 문자를 빼거나 값 전체를 큰따옴표로 감쌀 것 (_style.md 3장)")
    return out


def links_in(body):
    body = FENCE.sub("", body)
    body = re.sub(r"`[^`\n]*`", "", body)
    for m in LINK.finditer(body):
        target = m.group(2).strip("<>")
        if re.match(r"^[a-z]+:", target):
            continue
        path, _, fragment = target.partition("#")
        yield m.group(0).startswith("!"), urllib.parse.unquote(path), urllib.parse.unquote(fragment)


def slug(heading):
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>", "", text).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def anchors(path, cache={}):
    """GitHub 앵커 규칙과 같게 중복 제목에 -1, -2를 붙인다."""
    if path not in cache:
        with open(path, encoding="utf-8") as fh:
            body = FENCE.sub("", frontmatter(fh.read())[1])
        seen, out = collections.Counter(), set()
        for heading in HEADING.findall(body):
            s = slug(heading)
            out.add(f"{s}-{seen[s]}" if seen[s] else s)
            seen[s] += 1
        cache[path] = out
    return cache[path]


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


def lead_sentences(body):
    """제목 아래 첫 문단의 문장 수. 첫 문단이 표, 알림 상자, 목록이면 0."""
    after = re.split(r"^# .*$", re.sub(r"<!--.*?-->", "", body, flags=re.S), maxsplit=1, flags=re.M)[-1]
    lead = after.strip().split("\n\n")[0]
    if re.match(r"[|>#`~]|!\[|[-*+] |\d+\. ", lead):
        return 0
    lead = FOOTNOTE_REF.sub("", re.sub(r"`[^`\n]*`", "x", lead))
    return len([s for s in re.split(r"(?<=[.!?])\s+", lead) if s.strip()])


def length_problems(text, fm, body):
    tags = [t for t in list_field(text[3:text.find("\n---", 3)], "tags").split(",") if t.strip()]
    counts = (
        ("summary", len(unquote(fm.get("summary", ""))), MAX_SUMMARY, "자"),
        ("tags", len(tags), MAX_TAGS, "개"),
        ("첫 문단", lead_sentences(body), MAX_LEAD_SENTENCES, "문장"),
    )
    return [f"{name} {n}{unit}({limit}{unit} 이내)" for name, n, limit, unit in counts if n > limit]


def home_section(text, title):
    m = re.search(rf"^## {title}\s*$(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def situation_problems(text):
    table = [line for line in home_section(text, "상황별로 찾기").splitlines() if line.startswith("|")]
    cells = [re.split(r"(?<!\\)\|", row)[1].strip() for row in table[2:]]
    odd = [c for c in cells if not c.endswith(("방법", "문제", "이유"))]
    out = [f"{len(cells)}줄({MAX_SITUATIONS}줄 이내)"] if len(cells) > MAX_SITUATIONS else []
    return out + ([f"'방법', '문제', '이유'로 끝나지 않는 줄 {len(odd)}개"] if odd else [])


def settled_questions(root, text):
    """대문의 '아직 확인되지 않은 것'이 가리키지만, 확인되지 않은 내용이 더는 없는 문서."""
    section = home_section(text, "아직 확인되지 않은 것")
    out = []
    for target in dict.fromkeys(path for _, path, _ in links_in(section) if path.endswith(".md")):
        path = os.path.normpath(os.path.join(root, target)).replace(os.sep, "/")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                if not OPEN_QUESTION.search(fh.read().split("\n## 출처")[0]):
                    out.append(target)
    return out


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


def kit_docs(root):
    manifest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit-manifest.json")
    if not os.path.exists(manifest):
        return set()
    with open(manifest, encoding="utf-8") as fh:
        files = json.load(fh)["files"]
    return {f for f in files if f.startswith(root + "/") and f.endswith(".md") and "/_" not in f}


def lint_handbook(cfg):
    root = cfg["handbook"]
    rep = Report(f"핸드북 ({root})")
    files = md_files(root)
    home = f"{root}/README.md"
    articles = [f for f in files if f != home]
    rep.info.append(f"문서 {len(articles)}개")
    if not set(articles) - kit_docs(root):
        rep.info.append("아직 비어 있음 (/handbook init 으로 생성)")
        return rep
    if not os.path.exists(home):
        rep.err(root, "README.md (대문) 없음")
    planned = planned_archive_paths(cfg)
    inbound = collections.Counter()
    owners = collections.defaultdict(list)
    diagrams = 0
    alerts = {}
    for f in files:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        fm, body = frontmatter(text)
        for is_img, target, fragment in links_in(body):
            path = os.path.normpath(os.path.join(os.path.dirname(f), target)).replace(os.sep, "/") if target else f
            if not os.path.exists(path) and path not in planned:
                rep.err(f, f"{'이미지' if is_img else '링크'} 대상 없음 → {target}")
                continue
            if target and not is_img:
                inbound[path] += 1
            if fragment and path.endswith(".md") and os.path.exists(path) and fragment.lower() not in anchors(path):
                rep.warn(f, f"링크한 절 없음 → {target}#{fragment}")
        for problem in footnote_problems(body):
            rep.err(f, f"각주 {problem}")
        diagrams += body.count("```mermaid")
        if inline_alerts(text):
            alerts[f] = len(inline_alerts(text))
        if f == home:
            for target in settled_questions(root, text):
                rep.warn(f, f"'아직 확인되지 않은 것'이 가리키는 문서에 확인되지 않은 내용이 없음 → {target}")
            if situation_problems(text):
                rep.warn(f, f"'상황별로 찾기' 표: {', '.join(situation_problems(text))} (_style.md 3.3)")
            if "/handbook absorb" in text:
                rep.warn(f, "옛 명령 /handbook absorb → /handbook update 로 고칠 것")
            continue
        if fm is None:
            rep.err(f, "frontmatter 없음")
            continue
        for problem in frontmatter_problems(text):
            rep.err(f, problem)
        for key in ("title", "category", "summary", "updated"):
            if not fm.get(key):
                rep.err(f, f"frontmatter '{key}' 없음")
        too_long = length_problems(text, fm, body)
        if too_long:
            rep.warn(f, f"분량 초과: {', '.join(too_long)} (_style.md 2.1, 3.1)")
        if "## 출처" not in body and fm.get("category") != "분류" and f != f"{root}/용어집.md":
            rep.warn(f, "'## 출처' 섹션 없음")
        if re.search(r"^## 역사\s*$", body, re.M):
            rep.warn(f, "'## 역사' 섹션: 이전 동작은 주의 사항으로, 이유는 결정기록으로 옮길 것 (_style.md 8장)")
        if len(text.encode()) > 40_000:
            rep.warn(f, f"{len(text.encode()) // 1000}KB: 하위 문서로 나눌 것 (_style.md 3.2)")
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
    if alerts:
        rep.warn(root, f"문서 {len(alerts)}개의 알림 상자 {sum(alerts.values())}개가 GitHub에서 일반 인용문으로 보임 (제목이 표시와 같은 줄에 있음) → python3 scripts/handbook/alerts.py")
    if not is_current(cfg):
        rep.err(toc_path(cfg), "목차가 최신이 아님 → python3 scripts/handbook/toc.py")
    plan = build_plan(root)
    for src, dest in plan["moves"].items():
        rep.warn(src, f"이미지 위치가 _style.md 4.2 와 다름 ({dest}) → python3 scripts/handbook/toc.py")
    for doc, path in plan["wiki"]:
        rep.warn(doc, f"GitHub에서 보이지 않는 Obsidian 이미지 링크 ({path}) → python3 scripts/handbook/toc.py")
    for path in plan["unused"]:
        rep.warn(path, "어느 문서도 쓰지 않는 이미지 → 사용자에게 확인한 뒤 python3 scripts/handbook/assets.py --apply --delete-unused")
    for doc, path in plan["no_alt"]:
        rep.warn(doc, f"대체 텍스트가 비었거나 기본 문구인 이미지 ({path}) → 이미지가 보여주는 내용을 쓸 것 (_style.md 4.2)")
    reported = {e.split(" → ")[-1] for e in rep.errors}
    for path, docs in plan["missing"]:
        if not any(os.path.basename(path) in r for r in reported):
            rep.err(", ".join(docs), f"이미지 대상 없음 → {path}")
    images = sum(ref.kind != "link" for refs in plan["refs"].values() for ref in refs)
    rep.info.append(f"다이어그램 {diagrams}개, 이미지 {images}개")
    stale = find_stale(files)
    if stale:
        rep.info.append(f"코드 확인 날짜 뒤에 근거 파일이 바뀐 문서 {len(stale)}개 → python3 scripts/handbook/stale.py")
    return rep


def kit_latest():
    home = os.path.join(os.path.expanduser("~"), ".wiki-kit.json")
    if not os.path.exists(home):
        return None, None
    kit = json.load(open(home, encoding="utf-8")).get("kit", "")
    changelog = os.path.join(kit, "CHANGELOG.md")
    if not kit or not os.path.exists(changelog):
        return None, None
    versions = [int(v) for v in re.findall(r"^## v(\d+)\b", open(changelog, encoding="utf-8").read(), re.M)]
    return (max(versions), kit) if versions else (None, None)


def print_kit(cfg):
    manifest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit-manifest.json")
    restyle = os.path.join(cfg["handbook"], "_restyle.json")
    version = json.load(open(manifest, encoding="utf-8"))["version"] if os.path.exists(manifest) else "?"
    pending = json.load(open(restyle, encoding="utf-8"))["pending"] if os.path.exists(restyle) else []
    print(f"\n== 키트 ==\n  설치된 버전 v{version}")
    latest, kit = kit_latest()
    if latest and isinstance(version, int) and latest > version:
        print(f'  새 버전 v{latest} 있음 → /handbook upgrade (터미널에서는 "{kit}/install.sh" . --commit)')
    if pending:
        print(f"  이미 쓴 문서에 적용하지 않은 작성 규칙: {', '.join(pending)} → /handbook restyle")


def main():
    cfg = load_config()
    rep = lint_handbook(cfg)
    rep.show()
    inbox = list_files(cfg, "inbox")
    print(f"\n== inbox ==\n  반영 안 된 메모 {len(inbox)}개" + (" → /handbook update" if inbox else ""))
    if os.path.exists(os.path.join(cfg["handbook"], "_archive-plan.json")):
        print("  진행 중인 아카이브 계획이 있음 (_archive-plan.json): update/init 이 중간에 멈췄을 수 있다")
    print_kit(cfg)
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
