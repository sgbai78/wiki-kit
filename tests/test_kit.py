"""키트를 임시 프로젝트에 설치하고 스크립트를 실제로 실행하는 회귀 테스트.

  python3 -m unittest discover tests
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HANDBOOK = "docs/handbook"
GUIDE = f"{HANDBOOK}/가이드"
DEPLOY = f"{GUIDE}/배포하는-방법.md"
KIT_GUIDE = f"{GUIDE}/핸드북을-관리하는-방법.md"


class KitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = os.path.realpath(tmp.name)
        # 설치 명령이 실제 홈의 .wiki-kit.json 을 덮어쓰지 않게 함
        self.env = {**os.environ, "HOME": self.tmp, "USERPROFILE": self.tmp, "PYTHONDONTWRITEBYTECODE": "1",
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        self.root = os.path.join(self.tmp, "project")
        self.new_repo(self.root)
        self.install()

    def new_repo(self, path):
        os.makedirs(path)
        self.git("init", "-q", cwd=path)

    def install(self):
        self.ok([sys.executable, os.path.join(KIT, "install.py"), self.root])
        self.write(f"{HANDBOOK}/README.md", "# 대문\n\n- [관리](가이드/핸드북을-관리하는-방법.md)\n- [배포](가이드/배포하는-방법.md)\n")
        self.doc(DEPLOY, "본문")
        self.script("toc.py")
        self.commit_all()

    def run_cmd(self, args, cwd=None):
        return subprocess.run(args, cwd=cwd or self.root, env=self.env, capture_output=True, text=True,
                              encoding="utf-8", stdin=subprocess.DEVNULL)

    def ok(self, args, cwd=None):
        r = self.run_cmd(args, cwd)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def git(self, *args, cwd=None):
        return self.ok(["git", "-c", "core.quotepath=false", *args], cwd)

    def script(self, name, *args, ok=True):
        cmd = [sys.executable, f"scripts/handbook/{name}", *args]
        return self.ok(cmd) if ok else self.run_cmd(cmd)

    def commit_all(self):
        self.git("add", "--", "docs", "scripts", ".claude", "CLAUDE.md")
        self.git("commit", "-qm", "기준")

    def path(self, rel):
        return os.path.join(self.root, rel)

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def read(self, rel):
        with open(self.path(rel), encoding="utf-8") as f:
            return f.read()

    def doc(self, rel, body, tags="tags: [a]", notes=""):
        title = os.path.basename(rel)[:-3].replace("-", " ")
        self.write(rel, f"---\ntitle: {title}\ncategory: 가이드\nsummary: 요약\n{tags}\nupdated: 2026-12-22\n---\n"
                        f"# {title}\n\n{body}\n\n## 출처\n{notes}")

    def config(self, *pairs):
        self.script("setup.py", "set", *pairs)

    def preview(self):
        return json.loads(self.script("commit.py", "preview"))


class DocumentedCommands(KitTest):
    def test_memo_commit_command_in_claude_md(self):
        command = re.search(r"`(git add -- <메모 경로>[^`]*)`", self.read("CLAUDE.md")).group(1)
        memo = "docs/inbox/2026-12-22-메모.md"
        self.write(memo, "메모\n")
        self.ok(["bash", "-c", command.replace("<메모 경로>", memo)])
        self.assertEqual(self.git("show", "--name-only", "--format=", "HEAD").split(), [memo])

    def test_no_document_tells_to_commit_untracked_files_by_path_only(self):
        for rel in ("CLAUDE.md", f"{HANDBOOK}/_style.md", KIT_GUIDE):
            for line in self.read(rel).splitlines():
                if re.search(r"git commit .* -- ", line):
                    self.assertIn("git add -- ", line, rel)

    def test_commit_run_includes_moved_image(self):
        self.write(f"{GUIDE}/image.png", "png")
        self.doc(DEPLOY, "![구성](image.png)")
        self.script("toc.py")
        self.script("commit.py", "run", "-m", "이미지 추가")
        self.assertEqual(self.git("status", "--short"), "")
        self.assertIn("assets/배포하는-방법/구성.png", self.git("show", "--name-only", "--format=", "HEAD"))


class ArchivePlan(KitTest):
    PLAN = f"{HANDBOOK}/_archive-plan.json"

    def test_empty_inbox_leaves_no_plan(self):
        self.assertEqual(json.loads(self.script("archive.py", "plan"))["count"], 0)
        self.assertFalse(os.path.exists(self.path(self.PLAN)))
        self.assertEqual(self.git("status", "--short"), "")

    def test_update_does_not_overwrite_init_plan(self):
        self.write("notes/a.md", "원본\n")
        self.config('init_sources=["notes/**/*.md"]')
        self.script("archive.py", "plan", "--init")
        before = self.read(self.PLAN)
        self.assertEqual(json.loads(self.script("archive.py", "plan"))["count"], 0)
        self.write("docs/inbox/2026-12-22-b.md", "메모\n")
        r = self.script("archive.py", "plan", ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("/handbook init", r.stderr)
        self.assertEqual(self.read(self.PLAN), before)

    def test_plan_file_is_not_committed(self):
        self.write("docs/inbox/2026-12-22-b.md", "메모\n")
        self.script("archive.py", "plan")
        self.assertEqual(self.preview()["doc_changes"], ["?? docs/inbox/2026-12-22-b.md"])


class Images(KitTest):
    def unused(self):
        return self.script("assets.py", ok=False).stdout.partition("쓰지 않는 이미지")[2]

    def test_obsidian_embed_becomes_markdown_image(self):
        self.write(f"{GUIDE}/Pasted image 1.png", "png")
        self.doc(DEPLOY, "![[Pasted image 1.png|300]]")
        self.assertEqual(self.unused(), "")
        self.script("toc.py")
        self.assertIn("![](../assets/배포하는-방법/Pasted%20image%201.png)", self.read(DEPLOY))
        self.assertTrue(os.path.exists(self.path(f"{HANDBOOK}/assets/배포하는-방법/Pasted image 1.png")))

    def test_obsidian_embed_found_by_name_with_alt(self):
        self.write(f"{HANDBOOK}/assets/image.png", "png")
        self.doc(DEPLOY, "![[image.png|배포 화면]]")
        self.script("toc.py")
        self.assertIn("![배포 화면](../assets/배포하는-방법/배포-화면.png)", self.read(DEPLOY))

    def test_obsidian_note_embed_is_untouched(self):
        self.doc(DEPLOY, "![[다른 문서]]")
        self.script("toc.py")
        self.assertIn("![[다른 문서]]", self.read(DEPLOY))

    def test_reference_image_is_used_and_moved_once(self):
        self.write(f"{GUIDE}/ref.png", "png")
        self.doc(DEPLOY, "![그림][r] ![그림][r]\n\n[r]: ref.png")
        self.assertEqual(self.unused(), "")
        self.script("toc.py")
        self.assertIn("\n[r]: ../assets/배포하는-방법/ref.png\n", self.read(DEPLOY))

    def test_linked_image_is_used_but_not_moved(self):
        self.write(f"{GUIDE}/big.png", "png")
        self.doc(DEPLOY, "[원본 크기](big.png)")
        self.assertEqual(self.unused(), "")
        self.script("toc.py")
        self.assertTrue(os.path.exists(self.path(f"{GUIDE}/big.png")))

    def test_unreferenced_image_is_still_unused(self):
        self.write(f"{GUIDE}/old.png", "png")
        self.doc(DEPLOY, "`![[old.png]]` 형식")
        self.assertIn("old.png", self.unused())


class SeparateArchive(KitTest):
    def setUp(self):
        super().setUp()
        self.archive = os.path.join(self.tmp, "arch")
        self.new_repo(self.archive)
        self.config("archive=../arch")
        self.write("docs/inbox/2026-12-22-a.md", "메모\n")
        self.commit_all()
        self.script("archive.py", "plan")
        self.script("archive.py", "move")

    def test_run_without_files_commits_both(self):
        self.script("commit.py", "run", "-m", "반영")
        self.assertEqual(self.git("status", "--short", cwd=self.archive), "")

    def test_selected_files_report_uncommitted_archive(self):
        out = self.script("commit.py", "run", "-m", "반영", "docs/inbox/2026-12-22-a.md")
        self.assertIn("커밋하지 않은 변경 1개", out)
        self.assertIn("../arch/2026-12/2026-12-22-a.md", out)

    def test_selected_files_can_name_archive_file(self):
        moved = "../arch/2026-12/2026-12-22-a.md"
        self.assertEqual(self.preview()["archive_changes"], [f"?? {moved}"])
        with open(os.path.join(self.archive, "other.md"), "w") as f:
            f.write("다른 작업")
        self.script("commit.py", "run", "-m", "반영", "docs/inbox/2026-12-22-a.md", moved)
        self.assertEqual(self.git("status", "--short", cwd=self.archive), "?? other.md\n")


class CommitPaths(KitTest):
    def test_staged_deletion(self):
        self.git("rm", "-q", KIT_GUIDE)
        self.script("commit.py", "run", "-m", "삭제")
        self.assertEqual(self.git("status", "--short"), "")

    def test_file_staged_then_removed(self):
        memo = "docs/inbox/2026-12-22-a.md"
        self.write(memo, "메모\n")
        self.git("add", "--", memo)
        self.script("archive.py", "plan")
        self.script("archive.py", "move")
        self.script("commit.py", "run", "-m", "반영")
        self.assertEqual(self.git("status", "--short"), "")

    def test_renamed_document(self):
        self.git("mv", DEPLOY, f"{GUIDE}/새-이름.md")
        self.script("commit.py", "run", "-m", "이름 변경")
        self.assertEqual(self.git("status", "--short"), "")

    def test_staged_code_change_stays_out(self):
        self.write("app.py", "x = 1\n")
        self.git("add", "--", "app.py")
        self.doc(DEPLOY, "고침")
        self.assertEqual(self.preview()["other_changes_not_committed"], 1)
        self.script("commit.py", "run", "-m", "수정")
        self.assertEqual(self.git("status", "--short"), "A  app.py\n")


class ProjectInSubfolder(KitTest):
    def setUp(self):
        self.repo = None
        super().setUp()

    def new_repo(self, path):
        self.repo = path
        super().new_repo(path)
        self.root = os.path.join(path, "app")
        os.makedirs(self.root)
        with open(os.path.join(path, "other.md"), "w") as f:
            f.write("다른 프로젝트")
        self.git("add", "--", "other.md", cwd=path)
        self.git("commit", "-qm", "other", cwd=path)

    def test_commit(self):
        self.config('init_sources=["**/*.md"]', "archive=../archive")
        self.commit_all()
        self.write("docs/inbox/2026-12-22-a.md", "메모\n")
        self.commit_all()
        os.remove(os.path.join(self.repo, "other.md"))
        self.script("archive.py", "plan")
        self.script("archive.py", "move")
        self.assertEqual(self.preview()["doc_changes"],
                         ["?? ../archive/2026-12/2026-12-22-a.md", " D docs/inbox/2026-12-22-a.md"])
        self.script("commit.py", "run", "-m", "반영")
        self.assertEqual(self.git("status", "--short"), " D ../other.md\n")


class TocAndLint(KitTest):
    def toc(self):
        self.script("toc.py")
        return self.read(f"{HANDBOOK}/_toc.md")

    def test_image_name_with_space(self):
        self.write(f"{GUIDE}/my diagram.png", "png")
        self.doc(DEPLOY, "![구성](<my diagram.png>)")
        self.script("toc.py")
        self.assertNotIn("ERROR", self.script("lint.py"))

    def test_missing_target_is_still_an_error(self):
        self.doc(DEPLOY, "[없음](no%20file.md)")
        self.script("toc.py")
        self.assertIn("링크 대상 없음 → no file.md", self.script("lint.py", ok=False).stdout)

    def test_nested_document_is_in_toc(self):
        self.doc(f"{HANDBOOK}/구성요소/하위/깊은-문서.md", "본문")
        self.assertRegex(self.toc(), r"## 구성요소\n\n- `docs/handbook/구성요소/하위/깊은-문서\.md`")

    def test_block_list_tags(self):
        self.doc(DEPLOY, "본문", tags='tags:\n  - 배포\n  - "deploy"')
        self.assertIn("(다른 이름: 배포, deploy)", self.toc())

    def test_empty_field_does_not_take_next_line(self):
        self.doc(DEPLOY, "본문")
        self.write(DEPLOY, self.read(DEPLOY).replace("summary: 요약", "summary:"))
        self.assertIn("**배포하는 방법**:  (다른 이름: a)", self.toc())

    def test_exclude_applies_to_root_folder(self):
        self.write("node_modules/x/README.md", "x")
        self.write("notes/node_modules/README.md", "x")
        self.write("notes/a.md", "x")
        self.config('init_sources=["n*/**/*.md"]')
        items = json.loads(self.script("archive.py", "plan", "--init"))["items"]
        self.assertEqual(list(items), ["notes/a.md"])


class ArchiveImages(KitTest):
    def test_images_are_copied_and_relinked(self):
        self.write("docs/inbox/img/my pic.png", "png")
        self.write("docs/inbox/img/wiki.png", "png")
        absolute = os.path.join(self.tmp, "shot.png")
        with open(absolute, "w") as f:
            f.write("png")
        self.write("docs/inbox/2026-12-22-a.md",
                   f"![a](img/my%20pic.png)\n![b](<img/my pic.png>)\n![[wiki.png|c]]\n![d]({absolute})\n![e](https://x.y/z.png)\n")
        self.script("archive.py", "plan")
        self.assertNotIn("찾지 못한", self.script("archive.py", "move"))
        self.assertTrue(self.read("docs/archive/2026-12/2026-12-22-a.md").endswith(
            "![a](assets/my%20pic.png)\n![b](assets/my%20pic.png)\n![c](assets/wiki.png)\n"
            "![d](assets/shot.png)\n![e](https://x.y/z.png)\n"))
        self.assertTrue(os.path.exists(self.path("docs/archive/2026-12/assets/my pic.png")))


class Footnotes(KitTest):
    def test_example_in_code_is_ignored(self):
        self.doc(DEPLOY, "나중[^7]. 먼저[^2]. 형식은 `[^9]`다.", notes="\n[^2]: 둘\n[^7]: 일곱\n")
        self.script("footnotes.py")
        text = self.read(DEPLOY)
        self.assertIn("나중[^1]. 먼저[^2]. 형식은 `[^9]`다.", text)
        self.assertTrue(text.endswith("[^1]: 일곱\n[^2]: 둘\n"), text)


class Installer(KitTest):
    def test_documented_git_add_covers_updated_kit_files(self):
        with open(os.path.join(KIT, "README.md"), encoding="utf-8") as f:
            section = f.read().split("### 4.4")[1].split("\n## ")[0]
        listed = [p for line in re.findall(r"^\s*git add ([^#\n]*)", section, re.M) for p in line.split()]
        files = [f for f in json.loads(self.read("scripts/handbook/kit-manifest.json"))["files"]
                 if "#" not in f and not f.endswith(".gitkeep")]
        for rel in files + [f"{HANDBOOK}/_config.json"]:
            self.assertTrue(any(rel == p or rel.startswith(p + "/") for p in listed), rel)


if __name__ == "__main__":
    unittest.main()
