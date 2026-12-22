#!/usr/bin/env python3
"""핸드북에 반영된 원본 메모를 아카이브로 옮긴다.

  python3 scripts/handbook/archive.py plan [--init]   옮길 파일과 아카이브 경로(ref)를 정해 계획 파일에 기록 (옮길 파일이 없으면 기록하지 않음)
  python3 scripts/handbook/archive.py show            계획 보기
  python3 scripts/handbook/archive.py move [--absorbed docs/handbook/_absorbed.json] [--dry-run]
  python3 scripts/handbook/archive.py cancel          계획 파일 삭제 (아무것도 옮기지 않음)

plan          : inbox(config.inbox)의 파일. --init 이면 처음 정리할 기존 원본(config.init_sources).
ref           : 아카이브 안의 경로 (예: 2026-11/auth-session.md). 핸드북 각주가 이 값을 쓴다.
                plan 단계에서 정해지므로, 핸드북을 쓰는 동안 각주에 미리 넣을 수 있다.
move          : 원본에 frontmatter(archived, original_path, absorbed_into)를 붙여 아카이브로 옮기고
                원본은 삭제한다. 원본이 참조하던 이미지는 아카이브에 복사하고 링크를 고친다
                (이미지 원본은 다른 문서가 쓸 수 있으므로 지우지 않는다).
archive 경로는 프로젝트 밖(별도 저장소)이어도 된다. 예: "../my-project-archive"
표준 라이브러리만 사용한다.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assets import handbook_files, image_refs, link_to, resolve, resolve_wiki  # noqa: E402
from config import file_date, list_files, load_config  # noqa: E402


def plan_path(cfg):
    return f"{cfg['handbook']}/_archive-plan.json"


def note_date(path, text):
    m = re.search(r"^date:\s*['\"]?(\d{4}-\d{2}-\d{2})", text[:2000], re.M)
    if m:
        return m.group(1)
    m = re.search(r"(20\d{2})[-_.]?(\d{2})[-_.]?(\d{2})", os.path.basename(path))
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.search(r"(20\d{2})[-_.]?(\d{2})(?!\d)", path)  # 폴더 이름의 연-월 (예: notes/2026-11/)
    if m:
        return f"{m.group(1)}-{m.group(2)}-01"
    return file_date(path)


def unique(ref, used, archive):
    base, ext = os.path.splitext(ref)
    n, candidate = 1, ref
    while candidate in used or os.path.exists(os.path.join(archive, candidate)):
        n += 1
        candidate = f"{base}-{n}{ext}"
    used.add(candidate)
    return candidate


def link_for(cfg, ref):
    base = cfg.get("archive_link_base", "").rstrip("/")
    if base:
        return f"{base}/{ref}"
    archive = os.path.normpath(cfg["archive"])
    if not archive.startswith(".."):
        return f"{archive}/{ref}".replace(os.sep, "/")  # 프로젝트 루트 기준 경로
    return ""  # 프로젝트 밖 아카이브: 링크 없이 ref 만 표기


def cmd_plan(cfg, init):
    mode = "init" if init else "inbox"
    files = list_files(cfg, "init_sources" if init else "inbox")
    pending = load_plan(cfg)["mode"] if os.path.exists(plan_path(cfg)) else mode
    if not files:
        if pending == mode and os.path.exists(plan_path(cfg)):
            os.remove(plan_path(cfg))
        print(json.dumps({"plan": None, "count": 0, "chars": 0, "items": {}}, ensure_ascii=False, indent=1))
        return
    if pending != mode:
        command = "init" if pending == "init" else "update"
        sys.exit(f"끝나지 않은 {command} 계획이 있어서 새 계획을 만들지 않았습니다 ({plan_path(cfg)}). "
                 f"먼저 /handbook {command} 을 마치거나, 그 계획을 버리려면 python3 scripts/handbook/archive.py cancel")
    archive, used, items = cfg["archive"], set(), {}
    for f in files:
        with open(f, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        date = note_date(f, text)
        ref = unique(f"{date[:7]}/{os.path.basename(f)}", used, archive)
        items[f] = {"ref": ref, "date": date, "chars": len(text), "link": link_for(cfg, ref)}
    data = {
        "mode": mode,
        "created": datetime.date.today().isoformat(),
        "archive": archive,
        "items": items,
    }
    os.makedirs(os.path.dirname(plan_path(cfg)), exist_ok=True)
    with open(plan_path(cfg), "w", encoding="utf-8", newline="") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(json.dumps({"plan": plan_path(cfg), "count": len(items),
                      "chars": sum(i["chars"] for i in items.values()), "items": items},
                     ensure_ascii=False, indent=1))


def load_plan(cfg):
    if not os.path.exists(plan_path(cfg)):
        sys.exit("계획 파일이 없습니다. 먼저 plan 을 실행하세요.")
    with open(plan_path(cfg), encoding="utf-8") as fh:
        return json.load(fh)


def add_frontmatter(text, fields):
    lines = [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in fields.items()]
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            head = [l for l in text[4:end].splitlines()
                    if l.split(":")[0].strip() not in fields]
            return "---\n" + "\n".join(head + lines) + text[end:]
    return "---\n" + "\n".join(lines) + "\n---\n\n" + text


def copy_images(src, text, dest_dir, month_dir, used):
    """원본이 참조하던 로컬 이미지를 <archive>/<YYYY-MM>/assets/ 로 복사하고 링크를 고친다."""
    copied, missing = {}, []
    folder = os.path.dirname(src) or "."
    for start, end, kind, target, alt in sorted(image_refs(text), reverse=True):
        if kind == "link":
            continue
        if kind == "wiki":
            path = resolve_wiki(src, target, folder, handbook_files(folder, want_images=True))
        elif target.startswith("/"):
            path = target
        else:
            path = resolve(src, target)
        if path is None:
            continue
        if not os.path.isfile(path):
            missing.append(target)
            continue
        if path not in copied:
            name = unique(f"assets/{os.path.basename(path)}", used, month_dir)
            os.makedirs(os.path.join(month_dir, "assets"), exist_ok=True)
            shutil.copy2(path, os.path.join(month_dir, name))
            copied[path] = link_to(os.path.join(dest_dir, "memo.md"), os.path.join(month_dir, name))
        text = text[:start] + (f"![{alt}]({copied[path]})" if kind == "wiki" else copied[path]) + text[end:]
    return text, list(copied), missing


def cmd_move(cfg, absorbed_path, dry):
    plan = load_plan(cfg)
    absorbed = {}
    if absorbed_path:
        with open(absorbed_path, encoding="utf-8") as fh:
            absorbed = json.load(fh)
    archive = plan["archive"]
    today = datetime.date.today().isoformat()
    moved, images, missing, skipped = [], [], [], []
    used_assets = {}
    for src, item in plan["items"].items():
        if not os.path.exists(src):
            skipped.append(src)
            continue
        dest = os.path.join(archive, item["ref"])
        if dry:
            moved.append(f"{src} → {dest}")
            continue
        with open(src, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        month_dir = os.path.join(archive, os.path.dirname(item["ref"]))
        used = used_assets.setdefault(month_dir, set())
        text, copied, miss = copy_images(src, text, os.path.dirname(dest), month_dir, used)
        images += copied
        missing += [f"{src}: {m}" for m in miss]
        text = add_frontmatter(text, {
            "date": item["date"],
            "archived": today,
            "original_path": src,
            "absorbed_into": absorbed.get(src, []),
        })
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        os.remove(src)
        try:
            os.removedirs(os.path.dirname(src))  # 비게 된 상위 폴더 정리 (비어 있지 않으면 멈춤)
        except OSError:
            pass
        moved.append(f"{src} → {dest}")
    if not dry:
        os.remove(plan_path(cfg))
        if absorbed_path and os.path.exists(absorbed_path):
            os.remove(absorbed_path)
    print(f"{'[미리보기] ' if dry else ''}옮긴 파일 {len(moved)}개")
    for line in moved[:20]:
        print(f"  {line}")
    if len(moved) > 20:
        print(f"  ... 외 {len(moved) - 20}개")
    if images:
        print(f"이미지 {len(images)}개를 아카이브에 복사 (원래 이미지는 그대로 둠)")
    if missing:
        print(f"찾지 못한 이미지 {len(missing)}개:")
        for m in missing[:10]:
            print(f"  {m}")
    if skipped:
        print(f"이미 없는 파일 {len(skipped)}개 건너뜀")
    if not dry:
        separate = subprocess.run(["git", "-C", archive, "rev-parse", "--show-toplevel"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        here = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        if separate and separate != here:
            print(f"아카이브는 별도 저장소입니다: {separate} 에서도 커밋하세요.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "show", "move", "cancel"])
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--absorbed")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    if a.cmd == "plan":
        cmd_plan(cfg, a.init)
    elif a.cmd == "show":
        print(json.dumps(load_plan(cfg), ensure_ascii=False, indent=1))
    elif a.cmd == "move":
        cmd_move(cfg, a.absorbed, a.dry_run)
    else:
        if os.path.exists(plan_path(cfg)):
            os.remove(plan_path(cfg))
        print("계획을 취소했습니다. 옮긴 파일은 없습니다.")


if __name__ == "__main__":
    main()
