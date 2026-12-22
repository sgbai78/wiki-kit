#!/usr/bin/env python3
"""핸드북 이미지를 _style.md 4.2의 위치로 옮기고, 쓰지 않는 이미지를 정리.

  python3 scripts/handbook/assets.py                            계획만 보여 줌
  python3 scripts/handbook/assets.py --apply                    옮기고 링크를 고친 뒤, 쓰지 않는 이미지는 물어보고 지움
  python3 scripts/handbook/assets.py --apply --delete-unused    쓰지 않는 이미지를 묻지 않고 지움

toc.py도 _toc.md를 쓴 뒤 tidy()로 같은 정리를 함.
표준 라이브러리만 사용.
"""
import argparse
import collections
import os
import re
import shutil
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import load_config  # noqa: E402

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
FENCE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1", re.S | re.M)
MD_IMAGE = re.compile(r"!\[([^\]]*)\]\((<[^>]+>|[^)\s]+)((?:\s+\"[^\"]*\")?)\)")
MD_LINK = re.compile(r"\]\((<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\)")
REF_IMAGE = re.compile(r"!\[([^\]]*)\](?:\[([^\]]*)\])?(?![\[(])")
REF_DEF = re.compile(r"^ {0,3}\[([^\]^][^\]]*)\]:[ \t]*(<[^>]+>|\S+)", re.M)
WIKI_IMAGE = re.compile(r"!\[\[([^\]|#\n]+)(?:#[^\]|\n]*)?(?:\|([^\]\n]*))?\]\]")
WIKI_SIZE = re.compile(r"^\d+(x\d+)?$")
HTML_IMG = re.compile(r"<img\b[^>]*>", re.I)
HTML_ATTR = r"""\b{}\s*=\s*(["'])(.*?)\1"""
GENERIC_NAME = re.compile(
    r"^(image|img|pasted[ _-]?image|screenshot|screen[ _-]?shot|스크린샷|화면[ _-]?캡처|캡처|untitled)([ _().-].*)?$|^[\d _:.T-]+$",
    re.I,
)
PLACEHOLDER_ALT = re.compile(r"^(alt|alt[ _-]?text|image|img|이미지|그림|사진|대체[ _-]?텍스트)$", re.I)

# kind가 link면 파일만 가리키는 링크라서 옮기거나 대체 텍스트를 검사하지 않음
Ref = collections.namedtuple("Ref", "start end kind path alt")


def is_private(path):
    return any(part.startswith("_") for part in path.split("/"))


def handbook_files(root, want_images):
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith("_")]
        for name in files:
            path = os.path.join(base, name).replace(os.sep, "/")
            if is_private(os.path.relpath(path, root).replace(os.sep, "/")):
                continue
            ext = os.path.splitext(name)[1].lower()
            if (ext in IMAGE_EXT) if want_images else ext == ".md":
                out.append(path)
    return sorted(out)


def norm(path):
    return os.path.normpath(path).replace(os.sep, "/")


def asset_key(root, doc):
    rel = os.path.relpath(doc, root).replace(os.sep, "/")
    stem = os.path.splitext(os.path.basename(rel))[0]
    if stem == "README" and "/" in rel:
        return rel.split("/")[0]
    return stem


def slug(text):
    text = re.sub(r"[^\w\s-]", "", text).strip()
    text = re.sub(r"[\s_]+", "-", text)
    return text[:40].strip("-")


def meaningful_alt(alt):
    alt = alt.strip()
    return "" if PLACEHOLDER_ALT.match(alt) or GENERIC_NAME.match(alt) else alt


def is_image(target):
    return os.path.splitext(urllib.parse.unquote(target.split("#")[0]))[1].lower() in IMAGE_EXT


def outside_code(text):
    hidden = [(m.start(), m.end()) for m in FENCE.finditer(text)]
    hidden += [(m.start(), m.end()) for m in re.finditer(r"`[^`\n]*`", text)]
    return lambda pos: not any(a <= pos < b for a, b in hidden)


def image_refs(text):
    visible = outside_code(text)
    inline = set()
    for m in MD_IMAGE.finditer(text):
        if visible(m.start()):
            inline.add(m.start(2))
            yield m.start(2), m.end(2), "md", m.group(2).strip("<>"), m.group(1)
    for m in MD_LINK.finditer(text):
        target = m.group(1).strip("<>")
        if visible(m.start()) and m.start(1) not in inline and is_image(target):
            yield m.start(1), m.end(1), "link", target, ""
    for m in WIKI_IMAGE.finditer(text):
        if visible(m.start()) and is_image(m.group(1).strip()):
            alt = (m.group(2) or "").strip()
            yield m.start(), m.end(), "wiki", m.group(1).strip(), "" if WIKI_SIZE.match(alt) else alt
    alts = {}
    for m in REF_IMAGE.finditer(text):
        if visible(m.start()):
            label = (m.group(2) or m.group(1)).strip().lower()
            alts[label] = alts.get(label) or m.group(1)
    for m in REF_DEF.finditer(text):
        target, label = m.group(2).strip("<>"), m.group(1).strip().lower()
        if visible(m.start()) and is_image(target):
            yield m.start(2), m.end(2), "ref" if label in alts else "link", target, alts.get(label, "")
    for m in HTML_IMG.finditer(text):
        if not visible(m.start()):
            continue
        src = re.search(HTML_ATTR.format("src"), m.group(0), re.I | re.S)
        alt = re.search(HTML_ATTR.format("alt"), m.group(0), re.I | re.S)
        if src:
            yield m.start() + src.start(2), m.start() + src.end(2), "html", src.group(2), alt.group(2) if alt else ""


def resolve(doc, target):
    if re.match(r"^[a-z]+:", target, re.I) or target.startswith(("/", "#")):
        return None
    return norm(os.path.join(os.path.dirname(doc), urllib.parse.unquote(target.split("#")[0])))


def resolve_wiki(doc, target, root, images):
    """Obsidian은 경로 없이 파일 이름만으로도 이미지를 찾음."""
    beside = norm(os.path.join(os.path.dirname(doc), target))
    for path in (beside, norm(os.path.join(root, target)), norm(target)):
        if os.path.isfile(path):
            return path
    named = [p for p in images if os.path.basename(p) == os.path.basename(target)]
    return named[0] if len(named) == 1 else beside


def link_to(doc, path):
    rel = os.path.relpath(path, os.path.dirname(doc)).replace(os.sep, "/")
    return rel.replace(" ", "%20")


def free_name(directory, name, taken):
    stem, ext = os.path.splitext(name)
    candidate, n = name, 1
    while f"{directory}/{candidate}" in taken or os.path.exists(f"{directory}/{candidate}"):
        n += 1
        candidate = f"{stem}-{n}{ext}"
    return candidate


def build_plan(root):
    docs = handbook_files(root, want_images=False)
    images = handbook_files(root, want_images=True)
    texts, refs, users, no_alt, wiki, linked = {}, {}, {}, [], [], set()
    for doc in docs:
        with open(doc, encoding="utf-8", newline="") as f:
            texts[doc] = f.read()
        for start, end, kind, target, alt in image_refs(texts[doc]):
            path = resolve_wiki(doc, target, root, images) if kind == "wiki" else resolve(doc, target)
            if path is None:
                continue
            refs.setdefault(doc, []).append(Ref(start, end, kind, path, alt))
            if kind == "link":
                linked.add(path)
                continue
            if kind == "wiki" and os.path.isfile(path):
                wiki.append((doc, path))
            entry = users.setdefault(path, {"docs": set(), "alt": ""})
            entry["docs"].add(doc)
            entry["alt"] = entry["alt"] or meaningful_alt(alt)
            if not meaningful_alt(alt):
                no_alt.append((doc, path))

    moves, missing, shared, taken = {}, [], [], set()
    for path in sorted(users):
        info = users[path]
        if not os.path.isfile(path):
            missing.append((path, sorted(info["docs"])))
            continue
        keys = {asset_key(root, d) for d in info["docs"]}
        if len(keys) > 1:
            shared.append((path, sorted(info["docs"])))
            continue
        directory = f"{root}/assets/{keys.pop()}"
        name = os.path.basename(path)
        stem, ext = os.path.splitext(name)
        if GENERIC_NAME.match(stem) and slug(info["alt"]):
            name = slug(info["alt"]) + ext.lower()
        if f"{directory}/{name}" == path:
            continue
        name = free_name(directory, name, taken)
        moves[path] = f"{directory}/{name}"
        taken.add(moves[path])

    used = set(users) | linked
    unused = [p for p in images if p not in used]
    return {"texts": texts, "refs": refs, "moves": moves, "missing": missing, "shared": shared, "unused": unused,
            "no_alt": no_alt, "wiki": wiki}


def apply_moves(root, plan):
    inside = root.rstrip("/") + "/"
    for src, dest in plan["moves"].items():
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if src.startswith(inside):
            os.replace(src, dest)
        else:
            shutil.copy2(src, dest)
    for doc, items in plan["refs"].items():
        text = plan["texts"][doc]
        changed = False
        for ref in sorted(items, reverse=True):
            convert = (doc, ref.path) in plan["wiki"] and ref.kind == "wiki"
            if ref.path in plan["moves"] or convert:
                link = link_to(doc, plan["moves"].get(ref.path, ref.path))
                text = text[:ref.start] + (f"![{ref.alt}]({link})" if convert else link) + text[ref.end:]
                changed = True
        if changed:
            with open(doc, "w", encoding="utf-8", newline="") as f:
                f.write(text)


def remove_empty_dirs(root):
    assets = f"{root}/assets"
    for base, dirs, files in os.walk(assets, topdown=False):
        if norm(base) != norm(assets) and not os.listdir(base):
            os.rmdir(base)


def show(plan, quiet=False):
    if plan["moves"]:
        print(f"옮기거나 이름을 바꿀 이미지 {len(plan['moves'])}개:")
        for src, dest in plan["moves"].items():
            print(f"  {src} → {dest}")
    if plan["wiki"]:
        print(f"표준 형식으로 바꿀 Obsidian 이미지 링크 {len(plan['wiki'])}개:")
        for doc, path in plan["wiki"]:
            print(f"  {path} ← {doc}")
    if plan["shared"]:
        print(f"여러 문서가 같이 쓰는 이미지 {len(plan['shared'])}개 (그대로 둠):")
        for path, docs in plan["shared"]:
            print(f"  {path} ← {', '.join(docs)}")
    if plan["missing"]:
        print(f"파일이 없는 이미지 링크 {len(plan['missing'])}개:")
        for path, docs in plan["missing"]:
            print(f"  {path} ← {', '.join(docs)}")
    if plan["unused"]:
        print(f"어느 문서도 쓰지 않는 이미지 {len(plan['unused'])}개:")
        for path in plan["unused"]:
            print(f"  {path}")
    if plan["no_alt"]:
        print(f"대체 텍스트가 비었거나 기본 문구인 이미지 {len(plan['no_alt'])}개 (대체 텍스트를 쓰면 다음 실행 때 이름도 바뀜):")
        for doc, path in plan["no_alt"]:
            print(f"  {path} ← {doc}")
    if not quiet and not any(plan[k] for k in ("moves", "wiki", "shared", "missing", "unused", "no_alt")):
        print("정리할 이미지 없음")


def tidy(root, delete_unused=False, quiet=False):
    root = norm(root)
    plan = build_plan(root)
    show(plan, quiet)
    apply_moves(root, plan)
    if plan["moves"]:
        print(f"이미지 {len(plan['moves'])}개를 옮기고 문서 링크를 고쳤습니다.")
    delete = delete_unused
    if plan["unused"] and not delete and sys.stdin.isatty():
        try:
            delete = input(f"쓰지 않는 이미지 {len(plan['unused'])}개를 지울까요? [y/N] ").strip().lower() == "y"
        except EOFError:
            print()
    if plan["unused"] and delete:
        for path in plan["unused"]:
            os.remove(path)
        print(f"쓰지 않는 이미지 {len(plan['unused'])}개를 지웠습니다.")
    elif plan["unused"]:
        print("쓰지 않는 이미지는 지우지 않았습니다. 지우려면 python3 scripts/handbook/assets.py --apply --delete-unused")
    remove_empty_dirs(root)
    return len(plan["missing"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--delete-unused", action="store_true")
    a = ap.parse_args()
    root = norm(load_config()["handbook"])
    if a.apply:
        sys.exit(1 if tidy(root, a.delete_unused) else 0)
    plan = build_plan(root)
    show(plan)
    if plan["moves"] or plan["wiki"] or plan["unused"]:
        print("\n적용하려면 --apply 를 붙여 다시 실행하세요.")
    sys.exit(1 if plan["missing"] else 0)


if __name__ == "__main__":
    main()
