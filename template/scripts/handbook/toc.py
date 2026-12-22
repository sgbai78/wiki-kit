#!/usr/bin/env python3
"""핸드북 목차(_toc.md)를 문서 frontmatter 로 만든다. 에이전트가 문서를 고를 때 이 파일 하나만 읽는다.

  python3 scripts/handbook/toc.py           _toc.md 다시 쓰기, 이미지 정리 (assets.py 의 tidy)
  python3 scripts/handbook/toc.py --check   _toc.md 가 최신이 아니면 종료 코드 1

목차 한 줄: 경로, title, summary, tags. 분류 목차(README.md)와 _ 로 시작하는 파일은 넣지 않는다.
표준 라이브러리만 사용한다.
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assets import tidy  # noqa: E402
from config import load_config  # noqa: E402

HEADER = """# 핸드북 목차

`scripts/handbook/toc.py`가 각 문서의 frontmatter로 만든다. 직접 고치지 않는다.
용어 정의는 [용어집](용어집.md)에 있다.
"""


def field(fm, key):
    m = re.search(rf"^{key}:[ \t]*(.*)$", fm, re.M)
    return unquote(m.group(1).strip()) if m else ""


def unquote(value):
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value


def list_field(fm, key):
    inline = field(fm, key).strip("[]").strip()
    if inline:
        return inline
    m = re.search(rf"^{key}:[ \t]*\n((?:[ \t]*-[ \t]+.*(?:\n|$))+)", fm, re.M)
    return ", ".join(unquote(x.strip()[1:].strip()) for x in m.group(1).splitlines()) if m else ""


def entries(root):
    out = collections.OrderedDict()
    for f in sorted(glob.glob(f"{root}/*/**/*.md", recursive=True)):
        f = f.replace(os.sep, "/")
        if os.path.basename(f).startswith("_") or f.endswith("/README.md") or "/_" in f:
            continue
        with open(f, encoding="utf-8") as fh:
            m = re.match(r"---\n(.*?)\n---\n", fh.read(), re.S)
        if not m:
            continue
        fm = m.group(1)
        tags = list_field(fm, "tags")
        line = f"- `{f}` **{field(fm, 'title')}**: {field(fm, 'summary')}"
        if tags:
            line += f" (다른 이름: {tags})"
        out.setdefault(f[len(root) + 1:].split("/")[0], []).append(line)
    return out


def render(root):
    parts = [HEADER]
    for category, lines in entries(root).items():
        parts.append(f"\n## {category}\n\n" + "\n".join(lines) + "\n")
    return "".join(parts)


def toc_path(cfg):
    return f"{cfg['handbook']}/_toc.md"


def is_current(cfg):
    path = toc_path(cfg)
    if not os.path.exists(path):
        return False
    with open(path, encoding="utf-8") as fh:
        return fh.read() == render(cfg["handbook"])


def main():
    cfg = load_config()
    if "--check" in sys.argv[1:]:
        if not is_current(cfg):
            sys.exit(f"{toc_path(cfg)} 가 최신이 아닙니다: python3 scripts/handbook/toc.py")
        return
    text = render(cfg["handbook"])
    with open(toc_path(cfg), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    print(f"{toc_path(cfg)}: 문서 {text.count(chr(10) + '- ')}개, {len(text)}자")
    tidy(cfg["handbook"], quiet=True)


if __name__ == "__main__":
    main()
