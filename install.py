#!/usr/bin/env python3
"""핸드북 키트를 프로젝트에 설치하거나, 이미 설치된 키트를 새 버전으로 갱신한다.

  python3 install.py <프로젝트 경로>

프로젝트에서 고치지 않은 키트 파일은 새 버전으로 바꾼다.
프로젝트에서 고친 파일은 그대로 두고, 새 버전을 옆에 <파일>.kit-new 로 둔다.
표준 라이브러리만 사용한다.
"""
import hashlib
import json
import os
import re
import shutil
import sys

# Windows는 파이프로 넘기는 출력을 cp949로 인코딩함
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

KIT = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(KIT, "template")
CHANGELOG = os.path.join(KIT, "CHANGELOG.md")
MANIFEST = "scripts/handbook/kit-manifest.json"
CONFIG = "docs/handbook/_config.json"
RESTYLE = "docs/handbook/_restyle.json"
RESTYLE_CMD = re.compile(r"/handbook restyle ([\d.]+)")
SECTION_FILE = "CLAUDE.handbook.md"
SECTION_KEY = "CLAUDE.md#프로젝트 문서"
# 사용자가 지운 뒤에는 갱신 때 다시 넣지 않는 파일
SAMPLES = {"docs/handbook/가이드/핸드북을-관리하는-방법.md"}
SECTION_HEADING = re.compile(r"^## 프로젝트 문서(와 위키)?\s*$", re.M)
VERSION = re.compile(r"^## v(\d+)\b.*$", re.M)
# 프로젝트에 커밋되지 않게 사용자 홈에 둠
KIT_HOME = os.path.join(os.path.expanduser("~"), ".wiki-kit.json")


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def template_files():
    out = {}
    for root, dirs, files in os.walk(TEMPLATE):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in files:
            if name.endswith(".pyc"):
                continue
            full = os.path.join(root, name)
            rel = os.path.relpath(full, TEMPLATE).replace(os.sep, "/")
            if rel not in (SECTION_FILE, CONFIG):
                out[rel] = full
    return dict(sorted(out.items()))


def changelog():
    if not os.path.exists(CHANGELOG):
        return 0, []
    text = read(CHANGELOG)
    marks = list(VERSION.finditer(text))
    entries = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        entries.append((int(m.group(1)), text[m.start():end].strip()))
    return max((v for v, _ in entries), default=0), entries


def decide(local, tpl, base):
    """base: 지난번에 이 프로젝트에 적용한 키트 내용의 해시."""
    if local is None:
        return "add"
    if sha(local) == sha(tpl):
        return "same"
    if base == sha(tpl):
        return "kept"
    if base is not None and sha(local) == base:
        return "update"
    return "conflict"


def claude_section(text):
    m = SECTION_HEADING.search(text)
    if not m:
        return None
    nxt = re.search(r"^## ", text[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(text)
    return m.start(), end


def main():
    if len(sys.argv) != 2:
        sys.exit("사용법: python3 install.py <프로젝트 경로>")
    dest = os.path.abspath(sys.argv[1])
    if not os.path.isdir(dest):
        sys.exit(f"폴더가 없습니다: {dest}")
    os.chdir(dest)
    manifest = json.loads(read(MANIFEST)) if os.path.exists(MANIFEST) else {"version": 0, "files": {}}
    old = manifest["files"]
    files = {}
    result = {"add": [], "update": [], "conflict": [], "remove": [], "orphan": []}

    for rel, full in template_files().items():
        tpl = read(full)
        local = read(rel) if os.path.exists(rel) else None
        if rel in SAMPLES and local is None and rel in old:
            files[rel] = old[rel]
            continue
        action = decide(local, tpl, old.get(rel))
        if action in ("add", "update"):
            write(rel, tpl)
        elif action == "conflict":
            write(rel + ".kit-new", tpl)
        files[rel] = sha(tpl)
        if action in result:
            result[action].append(rel)

    for rel, base in old.items():
        if rel in files or rel == SECTION_KEY:
            continue
        if os.path.exists(rel) and sha(read(rel)) == base:
            os.remove(rel)
            result["remove"].append(rel)
        elif os.path.exists(rel):
            result["orphan"].append(rel)

    tpl_section = read(os.path.join(TEMPLATE, SECTION_FILE)).rstrip("\n") + "\n"
    claude = read("CLAUDE.md") if os.path.exists("CLAUDE.md") else ""
    span = claude_section(claude)
    local_section = claude[span[0]:span[1]].rstrip("\n") + "\n" if span else None
    action = decide(local_section, tpl_section, old.get(SECTION_KEY))
    if action == "add":
        write("CLAUDE.md", claude + ("\n" if claude else "") + tpl_section)
    elif action == "update":
        rest = claude[span[1]:]
        write("CLAUDE.md", claude[:span[0]] + tpl_section + ("\n" + rest if rest else ""))
    elif action == "conflict":
        write("CLAUDE.md.kit-new", tpl_section)
    files[SECTION_KEY] = sha(tpl_section)
    if action in result:
        result[action].append("CLAUDE.md의 '## 프로젝트 문서' 절")

    tpl_config = json.loads(read(os.path.join(TEMPLATE, CONFIG)))
    if not os.path.exists(CONFIG):
        write(CONFIG, json.dumps(tpl_config, ensure_ascii=False, indent=2) + "\n")
        result["add"].append(CONFIG)
    else:
        config = json.loads(read(CONFIG))
        missing = [k for k in tpl_config if k not in config]
        if missing:
            config.update({k: tpl_config[k] for k in missing})
            write(CONFIG, json.dumps(config, ensure_ascii=False, indent=2) + "\n")
            result["update"].append(f"{CONFIG} (새 설정 키: {', '.join(missing)})")

    latest, entries = changelog()
    installed = manifest.get("version", 0)
    write(MANIFEST, json.dumps({"version": latest, "files": files}, ensure_ascii=False, indent=2) + "\n")
    with open(KIT_HOME, "w", encoding="utf-8", newline="") as fh:
        fh.write(json.dumps({"kit": KIT.replace(os.sep, "/")}, ensure_ascii=False) + "\n")

    labels = {
        "add": "추가", "update": "새 버전으로 바꿈", "remove": "키트에서 빠져 지움",
        "conflict": "프로젝트에서 고친 파일이라 그대로 둠. 새 버전은 <파일>.kit-new",
        "orphan": "키트에서 빠졌지만 프로젝트에서 고친 파일이라 그대로 둠",
    }
    for key, label in labels.items():
        if result[key]:
            print(f"{label}: {len(result[key])}개")
            for rel in result[key]:
                print(f"  - {rel}")
    if not any(result.values()):
        print("바뀐 파일 없음")
    if result["conflict"]:
        print("\n.kit-new 파일을 원래 파일과 비교해서 필요한 부분을 옮긴 뒤, .kit-new 파일을 지우세요.")
    has_handbook = os.path.exists("docs/handbook/README.md")
    new_entries = [text for v, text in reversed(entries) if v > installed]
    if new_entries and (installed or has_handbook):
        print(f"\n== 키트 변경 내역 (v{installed} 이후) ==" if installed else "\n== 키트 변경 내역 ==")
        print("\n\n".join(new_entries))
    rules = [r for text in new_entries for r in RESTYLE_CMD.findall(text)]
    if rules and has_handbook:
        pending = json.loads(read(RESTYLE))["pending"] if os.path.exists(RESTYLE) else []
        pending += [r for r in dict.fromkeys(rules) if r not in pending]
        write(RESTYLE, json.dumps({"pending": pending}, ensure_ascii=False) + "\n")
        print(f"\n이미 쓴 문서에 적용할 작성 규칙: {', '.join(pending)} → 채팅창에서 /handbook restyle")
    print(f"\n완료 (키트 v{latest}). 바뀐 키트 파일은 문서 변경과 따로 커밋하세요.")
    if not installed and not has_handbook:
        print("다음: 이 프로젝트에서 Claude Code를 새로 열고 /handbook init")


if __name__ == "__main__":
    main()
