#!/usr/bin/env python3
"""각주의 '코드 확인' 날짜 뒤에 바뀐 근거 파일을 찾는다. 문서는 고치지 않는다.

  python3 scripts/handbook/stale.py             문서별 개수
  python3 scripts/handbook/stale.py <파일...>   지정한 문서의 각주별 목록

근거 파일은 프로젝트와 그 옆 폴더의 저장소에서 찾는다. 저장소가 없는 근거는 세지 않는다.
표준 라이브러리만 사용한다.
"""
import collections
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import load_config, md_files  # noqa: E402

DEF = re.compile(r"^\[\^([\w-]+)\]: (.*)$", re.M)
# 파일 이름에 든 날짜는 확인 날짜로 세지 않음
DATE = r"(?<![A-Za-z0-9_./@+-])\d{4}-\d{2}-\d{2}(?![A-Za-z0-9_/@+-]|\.[A-Za-z0-9])"
CHECKED = re.compile(rf"({DATE})(?:(?!{DATE}).)*?코드 확인((?:(?!{DATE}).)*)")
DETAIL = re.compile(r"\([^)]*\)|'[^']*'|`[^`]*`")
PATH = re.compile(r"[\w.@+-]+(?:/[\w.@+-]*)+")
PARTICLE = re.compile(r"(\.[A-Za-z0-9]+)[가-힣]+$")

Evidence = collections.namedtuple("Evidence", "label path checked changed")


def git(folder, *args):
    try:
        r = subprocess.run(["git", "-C", folder, "-c", "core.quotepath=false", *args],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout if r.returncode == 0 else ""


def cited(text):
    for label, note in DEF.findall(text):
        for checked, rest in CHECKED.findall(note):
            for path in PATH.findall(DETAIL.sub(" ", rest)):
                yield label, PARTICLE.sub(r"\1", path).rstrip("."), checked


def locate(path):
    """(저장소 폴더, 저장소 안의 경로). 저장소를 찾지 못하면 None."""
    root = os.getcwd()
    first, _, rest = path.partition("/")
    if first == os.path.basename(root):
        return root, rest
    if os.path.exists(os.path.join(root, first)):
        return root, path
    sibling = os.path.join(os.path.dirname(root), first)
    return (sibling, rest) if os.path.isdir(sibling) else None


def last_changes(folder, since):
    """{저장소 최상위 기준 경로: 마지막 커밋 날짜}"""
    out, date = {}, ""
    for line in git(folder, "log", f"--since={since} 00:00", "--format=%x00%cs", "--name-only", "--no-renames").splitlines():
        if line.startswith("\0"):
            date = line[1:]
        elif line:
            out[line] = max(date, out.get(line, ""))
    return out


def find_stale(docs):
    """{문서: [Evidence, ...]}. changed 가 빈 값이면 파일이 없어진 근거."""
    found = []
    since = {}
    for doc in docs:
        with open(doc, encoding="utf-8") as fh:
            text = fh.read()
        for label, path, checked in cited(text):
            place = locate(path)
            if place:
                found.append((doc, label, path, checked, *place))
                since[place[0]] = min(checked, since.get(place[0], checked))
    changes, prefix = {}, {}
    for folder, date in since.items():
        if git(folder, "rev-parse", "HEAD"):
            prefix[folder] = git(folder, "rev-parse", "--show-prefix").strip()
            changes[folder] = last_changes(folder, date)
    out = collections.defaultdict(list)
    for doc, label, path, checked, folder, inner in found:
        if folder not in changes:
            continue
        full = os.path.join(folder, inner)
        if not os.path.exists(full):
            out[doc].append(Evidence(label, path, checked, ""))
            continue
        key = prefix[folder] + inner
        if os.path.isdir(full):
            under = key.rstrip("/") + "/" if key.strip("/") else ""
            changed = max((d for f, d in changes[folder].items() if f.startswith(under)), default="")
        else:
            changed = changes[folder].get(key, "")
        if changed > checked:
            out[doc].append(Evidence(label, path, checked, changed))
    return dict(out)


def main():
    cfg = load_config()
    stale = find_stale(sys.argv[1:] or md_files(cfg["handbook"]))
    if not stale:
        print("확인한 날짜 뒤에 바뀐 근거 없음")
    for doc, items in sorted(stale.items(), key=lambda x: -len(x[1])):
        gone = sum(not e.changed for e in items)
        print(f"{doc}: 바뀐 근거 {len(items)}개" + (f" (없어진 파일 {gone}개)" if gone else ""))
        if sys.argv[1:]:
            for e in items:
                state = f"{e.changed} 변경" if e.changed else "파일 없음"
                print(f"  - [^{e.label}] {e.checked} 확인, {state}: {e.path}")


if __name__ == "__main__":
    main()
