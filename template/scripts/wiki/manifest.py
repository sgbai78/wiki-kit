#!/usr/bin/env python3
"""에이전트 위키의 변경 추적과 배치 나누기. LLM이 아니라 이 스크립트가 '무엇이 바뀌었나'를 정한다.

사용법 (프로젝트 루트에서):
  python3 scripts/wiki/manifest.py status            핸드북에서 바뀐 문서
  python3 scripts/wiki/manifest.py batches [--all]   처리할 문서를 배치로 (기본: 새 문서 + 바뀐 문서)
  python3 scripts/wiki/manifest.py batches --init    처음 정리할 기존 원본(init_sources) 전체를 배치로
  python3 scripts/wiki/manifest.py commit            현재 상태를 docs/wiki/_manifest.json 에 기록
  python3 scripts/wiki/manifest.py reset --yes       에이전트 위키를 비운다 (_schema.md, config.json 은 남김)
  python3 scripts/wiki/manifest.py history           마지막 commit 이후 바뀐 핸드북 문서의 git diff (역사 기록용)

에이전트 위키의 원천은 config.json 의 sources (기본: 핸드북)다.
표준 라이브러리만 사용한다.
"""
import argparse
import datetime
import fnmatch
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys

CONFIG = "docs/wiki/config.json"
KEEP_ON_RESET = {"_schema.md", "config.json"}
EMPTY_INDEX = """---
type: index
title: 위키 목차
updated: {today}
---
# 위키 목차

## 어디서 시작할까
(비어 있다. `/wiki build`를 실행하면 organizer가 채운다.)

## 목록
"""


def load_config():
    if not os.path.exists(CONFIG):
        sys.exit(f"{CONFIG} 가 없습니다. 프로젝트 루트에서 실행하세요.")
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def expand(patterns, exclude):
    files = set()
    for pattern in patterns:
        files.update(glob.glob(pattern, recursive=True))
    files = {f.replace(os.sep, "/") for f in files if os.path.isfile(f)}
    return sorted(f for f in files if not any(fnmatch.fnmatch(f, p) for p in exclude))


def list_files(cfg, key="sources"):
    return expand(cfg[key], cfg.get("exclude", []))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def file_date(path):
    """git 마지막 커밋 날짜, 없으면 수정 시각."""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", path],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
        if out:
            return out
    except (OSError, subprocess.SubprocessError):
        pass
    return datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat()


def manifest_path(cfg):
    return f"{cfg['agent_wiki']}/_manifest.json"


def load_manifest(cfg):
    path = manifest_path(cfg)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"files": {}}


def status(cfg):
    old = load_manifest(cfg)["files"]
    current = {f: sha(f) for f in list_files(cfg)}
    return {
        "new": sorted(f for f in current if f not in old),
        "changed": sorted(f for f in current if f in old and old[f] != current[f]),
        "deleted": sorted(f for f in old if f not in current),
        "unchanged": sum(1 for f in current if old.get(f) == current[f]),
        "total": len(current),
    }


def make_batches(files, limit, states=None):
    """글자 수 기준으로 묶는다. 같은 폴더끼리 최대한 같이 둔다.
    limit 보다 큰 파일은 혼자 한 배치가 되고 split=true 로 표시된다."""
    batches, cur, size = [], [], 0
    for f in sorted(files, key=lambda p: (os.path.dirname(p), p)):
        with open(f, encoding="utf-8", errors="replace") as fh:
            n = len(fh.read())
        item = {"path": f, "chars": n, "date": file_date(f)}
        if states and f in states:
            item["state"] = states[f]
        if n > limit:
            item["split"] = True
            batches.append([item])
            continue
        if cur and size + n > limit:
            batches.append(cur)
            cur, size = [], 0
        cur.append(item)
        size += n
    if cur:
        batches.append(cur)
    return [
        {"batch": f"batch-{i + 1:02d}", "chars": sum(x["chars"] for x in b), "files": b}
        for i, b in enumerate(batches)
    ]


def git(*args):
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True, timeout=30)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


HISTORY_HEADING = "## 역사"
MAX_DIFF = 20000


def history(cfg):
    """마지막 commit 이후 바뀐 핸드북 문서마다 git diff 와 커밋 목록을 낸다.
    diff 가 이미 '## 역사' 섹션에 줄을 더했다면 (absorb 나 사람이 이미 기록) touches_history=true."""
    base = load_manifest(cfg).get("git_head", "")
    if not base or subprocess.run(["git", "cat-file", "-e", base + "^{commit}"],
                                  capture_output=True).returncode != 0:
        return {"base": base or None, "files": [],
                "note": "기준 커밋이 없어 역사를 만들 수 없음 (git 저장소가 아니거나 첫 실행)"}
    # base 이후에 키트가 만든 문서 커밋(commit_prefix)이 있으면, 가장 최근 것을 기준으로 삼는다.
    # 그 커밋에는 지난 update 가 쓴 역사가 이미 들어 있으므로, 그 뒤의 변경만 보면 된다.
    prefix = cfg.get("commit_prefix", "docs(wiki)")
    for line in git("log", "--format=%H%x09%s", f"{base}..HEAD").splitlines():
        h, _, subject = line.partition("\t")
        if subject.startswith(prefix):
            base = h
            break
    s = status(cfg)
    out = []
    for f in s["changed"]:
        diff = git("diff", "--unified=3", base, "--", f)
        if not diff.strip():
            continue
        commits = []
        for line in git("log", "--format=%h%x09%cs%x09%s", f"{base}..HEAD", "--", f).splitlines():
            h, d, subj = (line.split("\t", 2) + ["", ""])[:3]
            commits.append({"hash": h, "date": d, "subject": subj})
        # diff 안에서 '## 역사' 아래에 추가된 줄이 있는지
        touches, in_history = False, False
        for line in diff.splitlines():
            body = line[1:] if line[:1] in "+- " else line
            if body.startswith("## "):
                in_history = body.strip() == HISTORY_HEADING
            elif line.startswith("+") and not line.startswith("+++") and in_history and body.strip():
                touches = True
        out.append({
            "path": f,
            "commits": commits,
            "uncommitted": bool(git("diff", "--name-only", "HEAD", "--", f).strip()),
            "touches_history": touches,
            "diff": diff[:MAX_DIFF],
            "truncated": len(diff) > MAX_DIFF,
        })
    return {"base": base, "files": out}


def commit(cfg):
    path = manifest_path(cfg)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = {"files": {f: sha(f) for f in list_files(cfg)}}
    head = git("rev-parse", "HEAD").strip()
    if head:
        data["git_head"] = head  # 다음 history 의 기준
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print(f"{path}: {len(data['files'])}개 파일 기록")


def reset(cfg):
    root = cfg["agent_wiki"]
    removed = 0
    for name in os.listdir(root):
        if name in KEEP_ON_RESET:
            continue
        path = os.path.join(root, name)
        if os.path.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
        removed += 1
    with open(os.path.join(root, "_index.md"), "w", encoding="utf-8") as f:
        f.write(EMPTY_INDEX.format(today=datetime.date.today().isoformat()))
    print(f"{root}: {removed}개 항목 삭제, _index.md 초기화 (_schema.md, config.json 유지)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "batches", "commit", "reset", "history"])
    ap.add_argument("--all", action="store_true", help="변경 여부와 관계없이 sources 전체")
    ap.add_argument("--init", action="store_true", help="init_sources(정리 전 기존 원본) 전체")
    ap.add_argument("--yes", action="store_true", help="reset 확인")
    a = ap.parse_args()
    cfg = load_config()
    limit = cfg.get("batch_chars", 60000)
    if a.cmd == "status":
        print(json.dumps(status(cfg), ensure_ascii=False, indent=1))
    elif a.cmd == "batches":
        if a.init:
            batches = make_batches(list_files(cfg, "init_sources"), limit)
        else:
            s = status(cfg)
            states = {f: "new" for f in s["new"]}
            states.update({f: "changed" for f in s["changed"]})
            files = list_files(cfg) if a.all else s["new"] + s["changed"]
            batches = make_batches(files, limit, states)
        print(json.dumps(batches, ensure_ascii=False, indent=1))
    elif a.cmd == "commit":
        commit(cfg)
    elif a.cmd == "history":
        print(json.dumps(history(cfg), ensure_ascii=False, indent=1))
    else:
        if not a.yes:
            sys.exit("에이전트 위키를 비웁니다. 확인했으면 --yes 를 붙이세요.")
        reset(cfg)


if __name__ == "__main__":
    main()
