#!/usr/bin/env python3
"""문서 변경만 골라 커밋한다. 코드 변경은 커밋에 넣지 않는다.

  python3 scripts/handbook/commit.py preview                     커밋될 문서 파일과, 커밋되지 않을 다른 변경 수
  python3 scripts/handbook/commit.py run -m "메시지" [파일 ...]   문서 변경을 커밋 (메시지 앞에 commit_prefix 가 붙는다. 빈 문자열이면 붙이지 않는다)

문서 변경: 핸드북, inbox, 프로젝트 안 아카이브 폴더의 변경과, 아카이브로 옮겨져 사라진 원본(init_sources, inbox).
작업 중에만 쓰는 계획 파일(_archive-plan.json, _absorbed.json)은 커밋하지 않는다.
run 에 파일을 주면 그 파일만 커밋한다. 같은 폴더를 다른 작업이 고치고 있을 때 쓴다.
아카이브가 별도 저장소면 preview 의 archive_changes 에 나온 경로도 줄 수 있다.
스테이징은 파일 경로를 하나씩 지정한다. 이미 스테이징된 다른 변경은 그대로 남는다 (git commit -- <경로>).
아카이브가 별도 저장소면 그 저장소에도 같은 메시지로 커밋한다.
표준 라이브러리만 사용한다.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import load_config, matches  # noqa: E402

DEFAULT_PREFIX = "docs(handbook)"
WORK_FILES = ("_archive-plan.json", "_absorbed.json")


def run(args, cwd=None):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)
    return r.returncode, r.stdout, r.stderr.strip()


def top(path="."):
    code, out, _ = run(["rev-parse", "--show-toplevel"], cwd=path)
    return os.path.realpath(out.strip()) if code == 0 else ""


def doc_paths(cfg):
    paths = [cfg["handbook"]]
    for pattern in cfg.get("inbox", []):
        base = pattern.split("*")[0].rstrip("/")
        if base:
            paths.append(base)
    archive = cfg.get("archive", "")
    separate = None
    if archive and os.path.isdir(archive):
        here, there = top("."), top(archive)
        if there and there != here:
            separate = archive
        elif there:
            paths.append(archive)
    paths = sorted({os.path.normpath(p).replace(os.sep, "/") for p in paths if os.path.exists(p)})
    return paths, separate


def status(paths=None, cwd=None):
    """경로는 cwd 기준. git status 는 저장소 루트 기준으로 출력하므로 바꾼다."""
    args = ["status", "--porcelain", "-z", "--untracked-files=all"]
    if paths is not None:
        args += ["--", *paths]
    code, out, err = run(args, cwd=cwd)
    if code != 0:
        sys.exit(f"git 저장소가 아닙니다: {err}")
    prefix = run(["rev-parse", "--show-prefix"], cwd=cwd)[1].strip() or "."

    def local(path):
        return os.path.relpath(path, prefix).replace(os.sep, "/")

    result, parts, i = {}, out.split("\0"), 0
    while i < len(parts):
        entry = parts[i]
        i += 1
        if len(entry) < 4:
            continue
        xy, path = entry[:2], entry[3:]
        result[local(path)] = xy
        if xy[0] in "RC" and i < len(parts):
            result[local(parts[i])] = "D "
            i += 1
    return result


def moved_sources(cfg):
    """아카이브로 옮긴 원본은 문서 폴더 밖에 있을 수 있어서 따로 찾는다."""
    patterns = cfg.get("init_sources", []) + cfg.get("inbox", [])
    return {p: xy for p, xy in status(["."]).items()
            if xy[1] == "D" and any(matches(p, pat) for pat in patterns)}


def doc_changes(cfg):
    paths, separate = doc_paths(cfg)
    changes = status(paths) if paths else {}
    changes.update(moved_sources(cfg))
    work = {f"{cfg['handbook']}/{name}" for name in WORK_FILES}
    changes = {p: xy for p, xy in changes.items() if p not in work or "D" in xy}
    return changes, separate


def archive_changes(separate):
    """프로젝트 루트 기준 경로 → (아카이브 저장소 기준 경로, 상태)."""
    return {os.path.normpath(os.path.join(separate, p)).replace(os.sep, "/"): (p, xy)
            for p, xy in status(["."], cwd=separate).items()}


def commit_paths(changes, message, cwd=None):
    """이미 스테이징된 삭제는 add 가, 스테이징만 하고 지운 파일은 commit 이 경로를 찾지 못해서 뺀다."""
    add = [p for p, xy in changes.items() if xy != "D "]
    if add:
        code, out, err = run(["add", "-A", "--", *add], cwd=cwd)
        if code != 0:
            sys.exit(f"스테이징 실패: {err or out}")
    paths = [p for p, xy in changes.items() if xy != "AD"]
    if not paths:
        return None
    code, out, err = run(["commit", "-m", message, "--", *paths], cwd=cwd)
    if code != 0:
        sys.exit(f"커밋 실패: {err or out}")
    return run(["rev-parse", "--short", "HEAD"], cwd=cwd)[1].strip()


def preview(cfg):
    changes, separate = doc_changes(cfg)
    others = [p for p in status() if p not in changes]
    result = {
        "prefix": cfg.get("commit_prefix", DEFAULT_PREFIX),
        "mode": cfg.get("commit_mode", "ask"),
        "doc_changes": [f"{xy} {p}" for p, xy in sorted(changes.items())],
        "other_changes_not_committed": len(others),
    }
    if separate:
        result["archive_repo"] = separate
        result["archive_changes"] = [f"{xy} {p}" for p, (_, xy) in sorted(archive_changes(separate).items())]
    return result


def commit(cfg, message, only):
    prefix = cfg.get("commit_prefix", DEFAULT_PREFIX)
    full = message if not prefix or message.startswith(prefix) else f"{prefix}: {message}"
    changes, separate = doc_changes(cfg)
    in_archive = archive_changes(separate) if separate else {}
    files, archived = sorted(changes), sorted(in_archive)
    if only:
        wanted = {os.path.normpath(p).replace(os.sep, "/") for p in only}
        unknown = sorted(wanted - set(files) - set(archived))
        if unknown:
            sys.exit(f"문서 변경이 아닌 파일: {', '.join(unknown)}")
        files = [p for p in files if p in wanted]
        archived = [p for p in archived if p in wanted]
    left = sorted(set(in_archive) - set(archived))
    done = {}
    if files:
        done["project"] = commit_paths({p: changes[p] for p in files}, full)
    if archived:
        done["archive"] = commit_paths(dict(in_archive[p] for p in archived), full, cwd=separate)
    done = {repo: commit_hash for repo, commit_hash in done.items() if commit_hash}
    if not done:
        print("커밋할 문서 변경이 없습니다.")
        return
    print(json.dumps({"message": full, "files": len(files), "commits": done}, ensure_ascii=False))
    if "archive" in done:
        print(f"아카이브 저장소({separate})는 push가 따로 필요합니다.")
    if left:
        print(f"아카이브 저장소({separate})에 커밋하지 않은 변경 {len(left)}개:")
        for p in left:
            print(f"  {p}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["preview", "run"])
    ap.add_argument("-m", "--message")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()
    cfg = load_config()
    if a.cmd == "preview":
        print(json.dumps(preview(cfg), ensure_ascii=False, indent=1))
    else:
        if not a.message:
            sys.exit("-m 으로 커밋 메시지를 주세요.")
        commit(cfg, a.message, a.files)


if __name__ == "__main__":
    main()
