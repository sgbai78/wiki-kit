"""표준 라이브러리만 사용한다."""
import datetime
import fnmatch
import glob
import json
import os
import subprocess
import sys

# Windows는 파이프로 넘기는 출력을 cp949로 인코딩함
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

CONFIG = "docs/handbook/_config.json"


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
    return sorted(f for f in files if not any(matches(f, p) for p in exclude))


def matches(path, pattern):
    """glob 처럼 `**/` 가 폴더 0개에도 맞게 한다."""
    return fnmatch.fnmatch(path, pattern) or fnmatch.fnmatch(path, pattern.replace("**/", ""))


def list_files(cfg, key):
    return expand(cfg.get(key, []), cfg.get("exclude", []))


def md_files(root):
    out = []
    for f in glob.glob(f"{root}/**/*.md", recursive=True):
        f = f.replace(os.sep, "/")
        if any(p.startswith("_") for p in f[len(root) + 1:].split("/")):
            continue
        out.append(f)
    return sorted(out)


def file_date(path):
    """git 마지막 커밋 날짜, 없으면 수정 시각."""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", path],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
        ).stdout.strip()
        if out:
            return out
    except (OSError, subprocess.SubprocessError):
        pass
    return datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat()
