#!/usr/bin/env python3
"""문서 폴더만 골라 커밋한다. 코드 변경은 커밋에 넣지 않는다.

  python3 scripts/wiki/commit.py preview            커밋될 문서 파일과, 커밋되지 않을 다른 변경 수
  python3 scripts/wiki/commit.py run -m "메시지"    문서 폴더만 커밋 (메시지 앞에 commit_prefix 가 붙는다)

문서 폴더: 핸드북, 에이전트 위키, inbox, 프로젝트 안 아카이브.
아카이브가 별도 저장소면 그 저장소에도 같은 메시지로 커밋한다.
이미 스테이징된 코드 변경은 그대로 스테이징 상태로 남는다 (git commit -- <경로>).
표준 라이브러리만 사용한다.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manifest import load_config  # noqa: E402


def run(args, cwd=None):
    r = subprocess.run(["git", *args], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def top(path="."):
    code, out, _ = run(["rev-parse", "--show-toplevel"], cwd=path)
    return os.path.realpath(out) if code == 0 else ""


def doc_paths(cfg):
    paths = [cfg["handbook"], cfg["agent_wiki"]]
    for pattern in cfg.get("inbox", []):
        base = pattern.split("*")[0].rstrip("/")
        if base:
            paths.append(base)
    archive = cfg.get("archive", "")
    separate = None
    if archive and os.path.isdir(archive):
        here, there = top("."), top(archive)
        if there and there != here:
            separate = archive  # 별도 저장소
        elif not os.path.normpath(archive).startswith(".."):
            paths.append(archive)
    paths = sorted({os.path.normpath(p).replace(os.sep, "/") for p in paths if os.path.exists(p)})
    return paths, separate


def changes(paths=None, cwd=None):
    args = ["-c", "core.quotepath=false", "status", "--porcelain", "--untracked-files=all"]
    if paths is not None:
        args += ["--", *paths]
    code, out, err = run(args, cwd=cwd)
    if code != 0:
        sys.exit(f"git 저장소가 아닙니다: {err}")
    return [line for line in out.splitlines() if line.strip()]


def preview(cfg):
    paths, separate = doc_paths(cfg)
    docs = changes(paths)
    others = [l for l in changes() if l not in docs]
    result = {
        "prefix": cfg.get("commit_prefix", "docs(wiki)"),
        "mode": cfg.get("commit_mode", "ask"),
        "doc_paths": paths,
        "doc_changes": docs,
        "other_changes_not_committed": len(others),
    }
    if separate:
        result["archive_repo"] = separate
        result["archive_changes"] = changes(cwd=separate)
    return result


def commit(cfg, message):
    prefix = cfg.get("commit_prefix", "docs(wiki)")
    full = message if message.startswith(prefix) else f"{prefix}: {message}"
    paths, separate = doc_paths(cfg)
    done = {}
    if changes(paths):
        run(["add", "-A", "--", *paths])
        code, out, err = run(["commit", "-m", full, "--", *paths])
        if code != 0:
            sys.exit(f"커밋 실패: {err or out}")
        done["project"] = run(["rev-parse", "--short", "HEAD"])[1]
    if separate and changes(cwd=separate):
        run(["add", "-A"], cwd=separate)
        code, out, err = run(["commit", "-m", full], cwd=separate)
        if code != 0:
            sys.exit(f"아카이브 저장소 커밋 실패: {err or out}")
        done["archive"] = run(["rev-parse", "--short", "HEAD"], cwd=separate)[1]
    if not done:
        print("커밋할 문서 변경이 없습니다.")
        return
    print(json.dumps({"message": full, "commits": done}, ensure_ascii=False))
    if "archive" in done:
        print(f"아카이브 저장소({separate})는 push가 따로 필요합니다.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["preview", "run"])
    ap.add_argument("-m", "--message")
    a = ap.parse_args()
    cfg = load_config()
    if a.cmd == "preview":
        print(json.dumps(preview(cfg), ensure_ascii=False, indent=1))
    else:
        if not a.message:
            sys.exit("-m 으로 커밋 메시지를 주세요.")
        commit(cfg, a.message)


if __name__ == "__main__":
    main()
