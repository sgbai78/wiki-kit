#!/usr/bin/env python3
"""핸드북 문서의 각주 번호를 본문에 처음 나오는 순서대로 다시 매긴다.

  python3 scripts/handbook/footnotes.py             모든 문서
  python3 scripts/handbook/footnotes.py <파일...>   지정한 문서만

번호만 바뀌므로 내용 변경과 따로 커밋한다.
표준 라이브러리만 사용한다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assets import outside_code  # noqa: E402
from config import load_config, md_files  # noqa: E402
from lint import FOOTNOTE_DEF as DEF, FOOTNOTE_REF as REF, footnote_problems  # noqa: E402

SOURCES = "\n## 출처\n"


def renumber(text):
    head, sep, notes = text.partition(SOURCES)
    if not sep:
        return text
    defs = dict(DEF.findall(notes))
    visible = outside_code(head)
    order = list(dict.fromkeys([m.group(1) for m in REF.finditer(head) if visible(m.start())] + list(defs)))
    new = {label: str(i + 1) for i, label in enumerate(order)}
    head = REF.sub(lambda m: f"[^{new[m.group(1)]}]" if visible(m.start()) else m.group(0), head)
    defs = {label: REF.sub(lambda m: f"[^{new.get(m.group(1), m.group(1))}]", note) for label, note in defs.items()}
    rest = DEF.sub("", notes).strip("\n")
    body = "\n".join(f"[^{new[label]}]: {defs[label]}" for label in order)
    return head + sep + "\n" + body + "\n" + (f"\n{rest}\n" if rest else "")


def main():
    cfg = load_config()
    files = sys.argv[1:] or md_files(cfg["handbook"])
    for f in files:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        problems = footnote_problems(text)
        if problems:
            print(f"건너뜀 {f}: {', '.join(problems)}")
            continue
        new = renumber(text)
        if new != text:
            with open(f, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
            print(f"고침 {f}")


if __name__ == "__main__":
    main()
