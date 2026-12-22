#!/usr/bin/env python3
"""핸드북 키트를 프로젝트에 설치하거나, 이미 설치된 키트를 새 버전으로 갱신한다.

  python3 install.py <프로젝트 경로> [경로 ...]   경로로 준 프로젝트에 설치하거나 갱신
  python3 install.py --all                       이 PC에서 설치한 적이 있는 모든 프로젝트를 갱신
  --commit                                       바뀐 키트 파일만 프로젝트마다 커밋

프로젝트에서 고치지 않은 키트 파일은 새 버전으로 바꾼다.
프로젝트에서 고친 파일은 그대로 두고, 새 버전을 옆에 <파일>.kit-new 로 둔다.
--commit 은 사용자가 고치고 커밋하지 않은 키트 파일이 있는 프로젝트를 건드리지 않는다.
표준 라이브러리만 사용한다.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

# Windows는 파이프로 넘기는 출력을 cp949로 인코딩함
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

KIT = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(KIT, "template")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(TEMPLATE, "scripts", "handbook"))
from toc import render  # noqa: E402

CHANGELOG = os.path.join(KIT, "CHANGELOG.md")
MANIFEST = "scripts/handbook/kit-manifest.json"
CONFIG = "docs/handbook/_config.json"
RESTYLE = "docs/handbook/_restyle.json"
TOC = "docs/handbook/_toc.md"
SKILL = ".claude/skills/handbook/SKILL.md"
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


def load_manifest():
    return json.loads(read(MANIFEST)) if os.path.exists(MANIFEST) else {"version": 0, "files": {}}


def kit_home():
    return json.loads(read(KIT_HOME)) if os.path.exists(KIT_HOME) else {}


def register(dest):
    projects = kit_home().get("projects", [])
    dest = dest.replace(os.sep, "/")
    if dest not in projects:
        projects.append(dest)
    write(KIT_HOME, json.dumps({"kit": KIT.replace(os.sep, "/"), "projects": projects}, ensure_ascii=False, indent=2) + "\n")


def toc_is_current():
    return os.path.exists(TOC) and read(TOC) == render("docs/handbook")


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout, r.stderr.strip()


def git_status(paths):
    """git status 는 저장소 루트 기준으로 출력하므로 프로젝트 기준 경로로 바꾼다."""
    prefix = git("rev-parse", "--show-prefix")[1].strip()
    out = git("status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", *paths)[1]
    return {entry[3 + len(prefix):]: entry[:2] for entry in out.split("\0") if entry}


def outside_section(text):
    span = claude_section(text)
    return (text[:span[0]].strip(), text[span[1]:].strip()) if span else (text.strip(), "")


def user_changes():
    """커밋하지 않은 키트 파일 가운데 내용이 설치 명령이 쓴 것과 다른 파일."""
    old, templates = load_manifest()["files"], template_files()
    out = []
    for rel in git_status([*templates, *(f for f in old if f != SECTION_KEY), CONFIG, "CLAUDE.md"]):
        local = read(rel) if os.path.exists(rel) else None
        known = {old.get(rel), sha(read(templates[rel])) if rel in templates else None}
        if rel == "CLAUDE.md" and local is not None:
            committed = git("show", "HEAD:./CLAUDE.md")[1]
            span = claude_section(local)
            section = local[span[0]:span[1]].rstrip("\n") + "\n" if span else ""
            same_section = sha(section) in {old.get(SECTION_KEY), sha(claude_template())}
            ours = same_section and outside_section(local) == outside_section(committed)
        elif rel == CONFIG and local is not None:
            ours = local == json.dumps(json.loads(read(os.path.join(TEMPLATE, CONFIG))), ensure_ascii=False, indent=2) + "\n"
        elif local is None:
            ours = rel not in templates
        else:
            ours = sha(local) in known
        if not ours:
            out.append(rel)
    return out


def commit(paths, first):
    changes = git_status(paths)
    if not changes:
        print("커밋할 키트 변경 없음")
        return True
    groups = {"추가": [], "새 버전으로 바꿈": [], "키트에서 빠져 지움": []}
    for rel, xy in sorted(changes.items()):
        groups["키트에서 빠져 지움" if "D" in xy else "추가" if xy[0] in "?A" else "새 버전으로 바꿈"].append(rel)
    subject = f"핸드북 키트 {'설치' if first else '갱신'} (v{changelog()[0]})"
    if json.loads(read(CONFIG)).get("commit_prefix", "docs(handbook)"):
        subject = f"chore(handbook): {subject}"
    body = "\n".join(f"- {label}: {', '.join(rels)}" for label, rels in groups.items() if rels)
    code, out, err = git("add", "--", *(p for p, xy in changes.items() if xy != "D "))
    if code == 0:
        code, out, err = git("commit", "-m", f"{subject}\n\n{body}", "--", *changes)
    if code != 0:
        git("reset", "-q", "--", *changes)
        print(f"커밋 실패: {err or out}\n설치한 파일은 그대로 있습니다. 원인을 해결한 뒤 같은 명령을 다시 실행하면 커밋합니다.")
        return False
    print(f"커밋: {git('rev-parse', '--short', 'HEAD')[1].strip()} {subject} (파일 {len(changes)}개)")
    return True


def claude_template():
    return read(os.path.join(TEMPLATE, SECTION_FILE)).rstrip("\n") + "\n"


def install():
    """현재 폴더에 설치한다. 돌려주는 값: 커밋할 수 있는 키트 파일 경로."""
    manifest = load_manifest()
    old = manifest["files"]
    toc_current = toc_is_current()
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

    tpl_section = claude_template()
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
    if toc_current and not toc_is_current():
        write(TOC, render("docs/handbook"))
        result["update"].append(TOC)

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
    rules = [r for v, text in reversed(entries) if v > installed for r in RESTYLE_CMD.findall(text)]
    if rules and has_handbook:
        pending = json.loads(read(RESTYLE))["pending"] if os.path.exists(RESTYLE) else []
        pending += [r for r in dict.fromkeys(rules) if r not in pending]
        write(RESTYLE, json.dumps({"pending": pending}, ensure_ascii=False) + "\n")
        print(f"\n이미 쓴 문서에 적용할 작성 규칙: {', '.join(pending)} → 채팅창에서 /handbook restyle")
    print(f"\n완료 (키트 v{latest}).")
    if not installed and not has_handbook:
        print("다음: 이 프로젝트에서 Claude Code를 새로 열고 /handbook init")
    elif SKILL in result["add"]:
        print("이 프로젝트에서 열려 있는 Claude Code를 종료하고 다시 여세요. /handbook 명령을 새로 설치해서 지금 열려 있는 세션에는 보이지 않습니다.")
    return sorted({*files, *old} - {SECTION_KEY}) + ["CLAUDE.md", CONFIG, MANIFEST, RESTYLE]


def run(dest, with_commit):
    os.chdir(dest)
    first = not os.path.exists(MANIFEST)
    if with_commit:
        if git("rev-parse", "--show-prefix")[0] != 0:
            print("git 저장소가 아니어서 설치하지 않음. --commit 없이 실행하면 설치만 합니다.")
            return False
        first = first or git("cat-file", "-e", f"HEAD:./{MANIFEST}")[0] != 0
        mixed = user_changes()
        if mixed:
            print("커밋하지 않은 변경이 있어서 설치하지 않음. 아래 파일을 먼저 커밋하거나 되돌리세요.")
            for rel in mixed:
                print(f"  - {rel}")
            return False
        toc_clean = not git_status([TOC])
    paths = install()
    register(dest)
    if not with_commit:
        print("바뀐 키트 파일은 문서 변경과 따로 커밋하세요. 같은 명령에 --commit 을 붙이면 키트 파일만 커밋합니다.")
        return True
    # 직접 고친 문서의 목차 변경이 키트 커밋에 섞이지 않게 함
    own_docs = [p for p in git_status(["docs/handbook"]) if p not in [*paths, TOC] and not p.endswith(".kit-new")]
    return commit(paths + [TOC] if toc_clean or not own_docs else paths, first)


def targets(paths, use_all):
    out = [os.path.abspath(p) for p in paths]
    for dest in out:
        if not os.path.isdir(dest):
            sys.exit(f"폴더가 없습니다: {dest}")
    for dest in kit_home().get("projects", []) if use_all else []:
        if os.path.exists(os.path.join(dest, MANIFEST)):
            out.append(os.path.abspath(dest))
        else:
            print(f"키트가 없어서 건너뜀: {dest} (목록에서 빼려면 {KIT_HOME} 의 projects 에서 지우세요)")
    return list(dict.fromkeys(out))


def print_changelog(dests):
    versions = []
    for dest in dests:
        os.chdir(dest)
        if os.path.exists(MANIFEST) or os.path.exists("docs/handbook/README.md"):
            versions.append(load_manifest().get("version", 0))
    entries = [text for v, text in reversed(changelog()[1]) if versions and v > min(versions)]
    if entries:
        print(f"== 키트 변경 내역 (v{min(versions)} 이후) ==\n" + "\n\n".join(entries) + "\n")


def main():
    ap = argparse.ArgumentParser(usage="python3 install.py [<프로젝트 경로> ...] [--all] [--commit]")
    ap.add_argument("projects", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--commit", action="store_true")
    a = ap.parse_args()
    if not a.projects and not a.all:
        ap.error("프로젝트 경로나 --all 을 주세요.")
    dests = targets(a.projects, a.all)
    if not dests:
        sys.exit("갱신할 프로젝트가 없습니다. 프로젝트 경로를 주고 한 번 설치하면 --all 의 대상이 됩니다.")
    print_changelog(dests)
    failed = []
    for dest in dests:
        print(f"== {dest} ==")
        if not run(dest, a.commit):
            failed.append(dest)
        print()
    if failed:
        sys.exit(f"끝내지 못한 프로젝트 {len(failed)}개: {', '.join(failed)}")


if __name__ == "__main__":
    main()
