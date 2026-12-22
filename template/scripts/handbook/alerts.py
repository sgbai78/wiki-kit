#!/usr/bin/env python3
"""알림 상자의 제목을 표시(`> [!WARNING]`) 다음 줄로 내린다. 문장은 바꾸지 않는다.

  python3 scripts/handbook/alerts.py             모든 문서
  python3 scripts/handbook/alerts.py <파일...>   지정한 문서만

형식만 바뀌므로 내용 변경과 따로 커밋한다.
표준 라이브러리만 사용한다.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assets import outside_code  # noqa: E402
from config import load_config, md_files  # noqa: E402

# GitHub는 표시와 같은 줄에 다른 글자가 있으면 일반 인용문으로 보여줌
INLINE = re.compile(
    r"^(?P<quote>[ \t]*>[ \t]*)(?P<mark>\[!(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION)\])"
    r"(?:[+-][ \t]*|[ \t]+(?=\S))(?P<title>.*?)[ \t]*$(?P<body>\n[ \t]*>[ \t]*\S)?", re.M | re.I)
SENTENCE = re.compile(r"[.!?](?:\[\^[\w-]+\])*$")


def inline_alerts(text):
    visible = outside_code(text)
    return [m for m in INLINE.finditer(text) if visible(m.start())]


def split_title(m):
    quote, title, body = m["quote"], m["title"], m["body"] or ""
    lines = [quote + m["mark"]]
    if title and body and "**" not in title and not SENTENCE.search(title):
        lines += [f"{quote}**{title}**", quote.rstrip()]
    elif title:
        lines.append(quote + title)
    return "\n".join(lines) + body


def fix(text):
    for m in reversed(inline_alerts(text)):
        text = text[:m.start()] + split_title(m) + text[m.end():]
    return text


def main():
    cfg = load_config()
    for f in sys.argv[1:] or md_files(cfg["handbook"]):
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        new = fix(text)
        if new != text:
            with open(f, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
            print(f"고침 {f}: 알림 상자 {len(inline_alerts(text))}개")


if __name__ == "__main__":
    main()
