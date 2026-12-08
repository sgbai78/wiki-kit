#!/usr/bin/env python3
"""처음 설정을 돕는다. /handbook init(또는 /handbook setup)이 사용자에게 묻기 전에 쓴다.

  python3 scripts/wiki/setup.py scan               프로젝트의 md 파일을 폴더별로 집계 (정리 대상 후보)
  python3 scripts/wiki/setup.py show               현재 설정과, 각 글롭에 잡히는 파일 수
  python3 scripts/wiki/setup.py set KEY=VALUE ...  설정 저장. VALUE 는 JSON (아니면 문자열로 저장)
      예: set 'init_sources=["docs/notes/**/*.md"]' archive=../my-archive configured=true

표준 라이브러리만 사용한다.
"""
import collections
import fnmatch
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manifest import CONFIG, expand, load_config  # noqa: E402

SKIP_DIRS = {".git", ".claude", "node_modules", "vendor", "dist", "build", "out", "target",
             ".venv", "venv", "env", "__pycache__", ".next", ".idea", ".vscode", "coverage"}
CONTAINERS = {"docs", "doc", "documentation"}
ROOT_DOCS = {"readme.md", "changelog.md", "license.md", "contributing.md", "claude.md",
             "code_of_conduct.md", "security.md"}


def managed_dirs(cfg):
    """키트가 관리하는 폴더: 후보에서 뺀다."""
    dirs = [cfg["agent_wiki"], cfg["handbook"], cfg.get("archive", "docs/archive")]
    for pattern in cfg.get("inbox", []):
        dirs.append(pattern.split("*")[0].rstrip("/"))
    return [os.path.normpath(d).replace(os.sep, "/") for d in dirs if d]


def scan(cfg):
    managed = managed_dirs(cfg)
    groups = collections.OrderedDict()
    for root, dirs, files in os.walk("."):
        rel_root = os.path.normpath(root).replace(os.sep, "/")
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        dirs[:] = [d for d in dirs
                   if os.path.normpath(os.path.join(rel_root, d)).replace(os.sep, "/") not in managed]
        for name in sorted(files):
            if not name.lower().endswith(".md"):
                continue
            path = os.path.normpath(os.path.join(rel_root, name)).replace(os.sep, "/")
            parts = path.split("/")
            # 최상위 폴더 단위로 묶는다. docs/ 같은 공용 폴더만 한 단계 더 들어간다.
            depth = 2 if parts[0].lower() in CONTAINERS else 1
            if len(parts) == 1:
                key, single = ("(루트 문서)" if name.lower() in ROOT_DOCS else "(루트)"), True
            elif len(parts) == depth:  # 공용 폴더 바로 아래 파일 (예: docs/plan.md)
                key, single = f"{parts[0]} (바로 아래 파일)", True
            else:
                key, single = "/".join(parts[:depth]), False
            g = groups.setdefault(key, {"folder": key, "globs": [], "files": 0, "kb": 0,
                                        "readme_like": 0, "samples": []})
            if single:
                g["globs"].append(path)  # 하나씩 (*.md 는 README 까지 잡는다)
            elif not g["globs"]:
                g["globs"].append(f"{key}/**/*.md")
            g["files"] += 1
            g["kb"] += os.path.getsize(path) / 1024
            if name.lower() in ROOT_DOCS:
                g["readme_like"] += 1
            if len(g["samples"]) < 3:
                g["samples"].append(path)
    out = sorted(groups.values(), key=lambda g: -g["files"])
    for g in out:
        g["kb"] = round(g["kb"])
        # 코드 폴더 안의 README 위주라면 메모가 아닐 가능성이 크다
        g["hint"] = "README류 위주 (보통 제외)" if g["readme_like"] * 2 >= g["files"] else ""
    return out


def show(cfg):
    report = {k: v for k, v in cfg.items()}
    for key in ("init_sources", "inbox", "sources"):
        report[f"{key}_matched"] = len(expand(cfg.get(key, []), cfg.get("exclude", [])))
    return report


def parse_value(raw):
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def set_values(pairs):
    cfg = load_config()
    for pair in pairs:
        if "=" not in pair:
            sys.exit(f"KEY=VALUE 형식이 아닙니다: {pair}")
        key, raw = pair.split("=", 1)
        cfg[key.strip()] = parse_value(raw)
    # 아카이브가 프로젝트 안에 있으면 다른 글롭에 잡히지 않게 제외 목록에 넣는다
    archive = os.path.normpath(cfg.get("archive", "docs/archive")).replace(os.sep, "/")
    if not archive.startswith(".."):
        pattern = f"{archive}/**"
        if pattern not in cfg.setdefault("exclude", []):
            cfg["exclude"].append(pattern)
    with open(CONFIG, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(json.dumps(show(cfg), ensure_ascii=False, indent=1))


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("scan", "show", "set"):
        sys.exit(__doc__)
    cfg = load_config()
    if sys.argv[1] == "scan":
        print(json.dumps(scan(cfg), ensure_ascii=False, indent=1))
    elif sys.argv[1] == "show":
        print(json.dumps(show(cfg), ensure_ascii=False, indent=1))
    else:
        set_values(sys.argv[2:])


if __name__ == "__main__":
    main()
