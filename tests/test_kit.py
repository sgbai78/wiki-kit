"""키트를 임시 프로젝트에 설치하고 스크립트를 실제로 실행하는 회귀 테스트.

  python3 -m unittest discover tests
"""
import hashlib
import json
import os
import re
import shutil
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
    def installer(self, *args, ok=True):
        cmd = [sys.executable, os.path.join(KIT, "install.py"), *args]
        return self.ok(cmd) if ok else self.run_cmd(cmd)

    def make_old(self, root):
        """이전 버전을 설치하고 커밋한 상태로 되돌린다."""
        self.root = root
        name = "scripts/handbook/kit-manifest.json"
        manifest = json.loads(self.read(name))
        for rel in ("scripts/handbook/stale.py", KIT_GUIDE):
            self.write(rel, self.read(rel).replace("tags: [", "tags: [옛태그, ") + "# 옛 버전\n")
            manifest["files"][rel] = hashlib.sha256(self.read(rel).encode()).hexdigest()
        self.write(name, json.dumps({**manifest, "version": 15}))
        self.script("toc.py")
        self.commit_all()

    def last_commit(self):
        return set(self.git("show", "--name-only", "--format=", "HEAD").split("\n")) - {""}

    def test_all_updates_and_commits_only_kit_files(self):
        first, second = self.root, os.path.join(self.tmp, "second")
        self.new_repo(second)
        self.root = second
        self.install()
        for root in (first, second):
            self.make_old(root)
            self.write("app.py", "작업 중")
            self.doc(DEPLOY, "작업 중인 문서")
            self.git("add", "--", "app.py")
        out = self.installer("--all", "--commit")
        self.assertEqual(out.count("== 키트 변경 내역 (v15 이후) =="), 1)
        for root in (first, second):
            self.root = root
            self.assertEqual(self.last_commit(), {
                "scripts/handbook/stale.py", "scripts/handbook/kit-manifest.json", KIT_GUIDE,
                f"{HANDBOOK}/_toc.md", f"{HANDBOOK}/_restyle.json"})
            self.assertIn("chore(handbook): 핸드북 키트 갱신 (v", self.git("log", "-1", "--format=%s"))
            self.assertEqual(self.git("status", "--porcelain").splitlines(), ["A  app.py", f" M {DEPLOY}"])
            self.script("toc.py", "--check")
        self.assertIn("커밋할 키트 변경 없음", self.installer("--all", "--commit"))

    def test_uncommitted_kit_file_stops_only_that_project(self):
        self.make_old(self.root)
        for rel, text in ((f"{HANDBOOK}/_style.md", "내 규칙"), ("CLAUDE.md", "내 안내"), (f"{HANDBOOK}/_config.json", "")):
            with self.subTest(rel):
                before = self.read(rel)
                self.write(rel, text + "\n" + before)
                r = self.installer(self.root, "--commit", ok=False)
                self.assertEqual(r.returncode, 1)
                self.assertIn(f"  - {rel}\n", r.stdout)
                self.assertIn("# 옛 버전", self.read("scripts/handbook/stale.py"))
                self.write(rel, before)
        self.installer(self.root, "--commit")

    def test_commit_after_plain_install_or_rejected_commit(self):
        self.make_old(self.root)
        self.write("CLAUDE.md", "# 내 프로젝트\n\n" + self.read("CLAUDE.md").replace("## 프로젝트 문서", "## 지운 절"))
        self.commit_all()
        hook = self.path(".git/hooks/commit-msg")
        self.write(".git/hooks/commit-msg", "#!/bin/sh\necho 키 없음 >&2\nexit 1\n")
        os.chmod(hook, 0o755)
        head = self.git("rev-parse", "HEAD")
        r = self.installer(self.root, "--commit", ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("커밋 실패: 키 없음", r.stdout)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.installer(self.root)
        os.remove(hook)
        self.installer(self.root, "--commit")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("CLAUDE.md", self.last_commit())

    def test_first_install_commit(self):
        self.root = os.path.join(self.tmp, "new")
        self.new_repo(self.root)
        self.write("CLAUDE.md", "작업 중인 안내\n")
        self.git("add", "--", "CLAUDE.md")
        self.git("commit", "-qm", "기준")
        self.write("docs/memo.md", "메모")
        self.installer(self.root, "--commit")
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "?? docs/memo.md\n")
        self.assertIn("핸드북 키트 설치 (v", self.git("log", "-1", "--format=%s"))

    def test_lint_points_to_the_upgrade_command(self):
        self.assertNotIn("/handbook upgrade", self.script("lint.py"))
        self.make_old(self.root)
        self.assertIn(f'→ /handbook upgrade (터미널에서는 "{KIT}/install.sh" . --commit)', self.script("lint.py").replace(os.sep, "/"))
        self.ok([os.path.join(KIT, "install.sh"), ".", "--commit"])
        self.assertNotIn("/handbook upgrade", self.script("lint.py"))

    def test_new_command_asks_to_reopen_claude_code(self):
        notice = "Claude Code를 종료하고 다시 여세요"
        self.assertNotIn(notice, self.installer(self.root))
        shutil.rmtree(self.path(".claude"))
        self.assertIn(notice, self.installer(self.root))

    def test_project_in_subfolder_is_committed(self):
        repo = os.path.join(self.tmp, "mono")
        self.new_repo(repo)
        self.root = os.path.join(repo, "한글 앱")
        os.makedirs(self.root)
        self.installer(self.root, "--commit")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_all_skips_removed_project(self):
        shutil.rmtree(self.root)
        self.root = self.tmp
        r = self.installer("--all", ok=False)
        self.assertIn("키트가 없어서 건너뜀", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "project")))


class Alerts(KitTest):
    def test_title_moves_below_the_mark(self):
        self.doc(DEPLOY, "> [!WARNING] 문서 간 불일치\n> 값이 다르다.\n\n> [!CAUTION] 먼저 백업하십시오. 되돌릴 수 없습니다.\n\n"
                         "> [!NOTE]\n> 그대로\n\n```\n> [!TIP] 코드 예시\n```")
        self.assertIn("알림 상자 2개", self.script("lint.py", ok=False).stdout)
        self.script("alerts.py")
        text = self.read(DEPLOY)
        self.assertIn("> [!WARNING]\n> **문서 간 불일치**\n>\n> 값이 다르다.\n", text)
        self.assertIn("> [!CAUTION]\n> 먼저 백업하십시오. 되돌릴 수 없습니다.\n\n", text)
        self.assertIn("> [!NOTE]\n> 그대로\n", text)
        self.assertIn("> [!TIP] 코드 예시", text)
        self.assertNotIn("알림 상자", self.script("lint.py", ok=False).stdout)
        self.assertEqual(self.script("alerts.py"), "")

    def test_only_given_documents_change(self):
        other = f"{HANDBOOK}/가이드/다른-문서.md"
        for path in (DEPLOY, other):
            self.doc(path, "> [!WARNING] 제목\n> 본문이다.")
        before = self.read(other)
        self.script("alerts.py", DEPLOY)
        self.assertIn("> [!WARNING]\n> **제목**\n", self.read(DEPLOY))
        self.assertEqual(self.read(other), before)

    def test_kit_files_do_not_use_inline_titles(self):
        for folder, _, names in os.walk(os.path.join(KIT, "template")):
            for name in names:
                if name.endswith(".md"):
                    with open(os.path.join(folder, name), encoding="utf-8") as f:
                        self.assertNotRegex(f.read(), r"(?m)^\s*> \[!\w+\][ \t]*\S", name)


class StaleEvidence(KitTest):
    def commit_code(self, repo, rel, text, date):
        path = os.path.join(repo, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        self.env.update(GIT_AUTHOR_DATE=f"{date}T12:00:00", GIT_COMMITTER_DATE=f"{date}T12:00:00")
        self.git("add", "--", rel, cwd=repo)
        self.git("commit", "-qm", "코드", "--", rel, cwd=repo)

    def setUp(self):
        super().setUp()
        self.server = os.path.join(self.tmp, "server")
        self.new_repo(self.server)

    def test_changed_and_missing_evidence(self):
        self.commit_code(self.root, "lib/old.py", "1", "2026-12-01")
        self.commit_code(self.root, "lib/new.py", "1", "2026-12-20")
        self.commit_code(self.server, "routes/한글.go", "1", "2026-12-20")
        self.doc(DEPLOY, "가[^1] 나[^2] 다[^3] 라[^4] 마[^5]", notes=(
            "[^1]: 2026-12-10 코드 확인 project/lib/old.py (`a/b.py`), project/lib/new.py '절'\n"
            "[^2]: 원본 2026-12/a.md (2026-12-01). 2026-12-10 사용자 결정과 코드 확인 server/routes/한글.go의 `run`\n"
            "[^3]: 2026-12-10 코드 확인 server/routes/\n"
            "[^4]: 2026-12-10 코드 확인 server/gone.go, unknown/x.go\n"
            "[^5]: 2026-12-20 코드 확인 lib/new.py\n"))
        out = self.script("stale.py", DEPLOY)
        self.assertEqual(re.findall(r"- (.*)", out), [
            "[^1] 2026-12-10 확인, 2026-12-20 변경: project/lib/new.py",
            "[^2] 2026-12-10 확인, 2026-12-20 변경: server/routes/한글.go",
            "[^3] 2026-12-10 확인, 2026-12-20 변경: server/routes/",
            "[^4] 2026-12-10 확인, 파일 없음: server/gone.go"])
        self.assertIn("바뀐 근거 4개 (없어진 파일 1개)", self.script("stale.py"))
        self.assertIn("근거 파일이 바뀐 문서 1개", self.script("lint.py", ok=False).stdout)

    def test_date_in_file_name_is_not_a_check_date(self):
        self.commit_code(self.root, "lib/run_2026-11-28.jsonl", "1", "2026-12-01")
        self.commit_code(self.root, "lib/2026-11-28/a.py", "1", "2026-12-01")
        self.commit_code(self.root, "lib/new.py", "1", "2026-12-20")
        self.doc(DEPLOY, "가[^1]", notes=(
            "[^1]: 2026-12-10 코드 확인 lib/run_2026-11-28.jsonl, lib/2026-11-28/a.py, lib/new.py\n"))
        self.assertEqual(re.findall(r"- (.*)", self.script("stale.py", DEPLOY)), [
            "[^1] 2026-12-10 확인, 2026-12-20 변경: lib/new.py"])

    def test_project_in_subfolder_of_repository(self):
        repo = os.path.join(self.tmp, "mono")
        self.new_repo(repo)
        self.root = os.path.join(repo, "app")
        os.makedirs(self.root)
        self.install()
        self.commit_code(repo, "app/lib/a.py", "1", "2026-12-20")
        self.commit_code(repo, "web/b.js", "1", "2026-12-20")
        self.doc(DEPLOY, "가[^1]", notes="[^1]: 2026-12-10 코드 확인 app/lib/a.py, web/b.js\n")
        self.assertIn("바뀐 근거 2개", self.script("stale.py"))

    def test_no_code_evidence(self):
        self.assertIn("바뀐 근거 없음", self.script("stale.py"))


class LintLimits(KitTest):
    def lint(self):
        self.script("toc.py")
        return self.script("lint.py")

    def test_fresh_kit_has_no_warning(self):
        self.assertIn("문제 없음", self.lint())

    def test_long_summary_tags_and_lead(self):
        self.doc(DEPLOY, "하나다.[^1] 둘이다. `a. b`는 셋이다.\n\n넷이다.", tags=f"tags: [{', '.join('abcdefghij')}]",
                 notes="\n[^1]: 근거\n")
        self.assertNotIn("분량 초과", self.lint())
        self.doc(DEPLOY, "하나다.[^1] 둘이다. 셋이다. 넷이다.", tags=f"tags: [{', '.join('abcdefghijk')}]", notes="\n[^1]: 근거\n")
        self.write(DEPLOY, self.read(DEPLOY).replace("summary: 요약", "summary: " + "가" * 81))
        self.assertIn("분량 초과: summary 81자(80자 이내), tags 11개(10개 이내), 첫 문단 4문장(3문장 이내)", self.lint())

    def test_lead_that_is_an_alert_is_not_counted(self):
        self.doc(DEPLOY, "> [!TIP]\n> **요약**\n>\n> 하나다. 둘이다. 셋이다. 넷이다.")
        self.assertNotIn("분량 초과", self.lint())

    def test_home_lists_a_settled_question(self):
        home = f"{HANDBOOK}/README.md"
        base = self.read(home)
        self.write(home, base + "\n## 아직 확인되지 않은 것\n\n> - 배포 여부: [배포](가이드/배포하는-방법.md)\n\n## 최근 변경\n\n`/handbook absorb`\n")
        self.doc(DEPLOY, "운영 서버 배포 여부는 확인되지 않았다.")
        self.assertNotIn("확인되지 않은 내용이 없음", self.lint())
        self.doc(DEPLOY, "운영 서버에 배포했다.")
        out = self.lint()
        self.assertIn("확인되지 않은 내용이 없음 → 가이드/배포하는-방법.md", out)
        self.assertIn("옛 명령 /handbook absorb", out)

    def test_home_situation_table(self):
        home = f"{HANDBOOK}/README.md"
        base = self.read(home)

        def lint_table(cells):
            rows = "".join(f"| {c} | [배포](가이드/배포하는-방법.md) |\n" for c in cells)
            self.write(home, f"{base}\n## 상황별로 찾기\n\n| 상황 | 볼 문서 |\n|---|---|\n{rows}\n## 분류\n\n| 가 | 나 |\n|---|---|\n| 표 | 밖 |\n")
            return self.lint()

        good = [r"`a \| b`로 배포하는 방법", "배포가 멈추는 문제", "직접 배포하는 이유"] * 5
        self.assertNotIn("상황별로 찾기", lint_table(good))
        self.assertIn("'상황별로 찾기' 표: 16줄(15줄 이내) (_style.md 3.3)", lint_table(good + good[:1]))
        self.assertIn("'이유'로 끝나지 않는 줄 2개 (_style.md 3.3)", lint_table(["배포할 때", "배포가 멈추면", "배포하는 방법"]))

    def test_home_template_follows_the_situation_rule(self):
        template = self.read(f"{HANDBOOK}/_templates/대문.md")
        rows = re.findall(r"(?m)^\| \{(.+?)\} \|", template)
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertRegex(row, "(방법|문제|이유)$")


class RestyleRules(KitTest):
    def test_changelog_rules_exist_in_style(self):
        style = self.read(f"{HANDBOOK}/_style.md")
        with open(os.path.join(KIT, "CHANGELOG.md"), encoding="utf-8") as f:
            rules = set(re.findall(r"/handbook restyle ([\d.]+)", f.read()))
        self.assertTrue(rules)
        for rule in rules:
            self.assertRegex(style, rf"(?m)^### {re.escape(rule)} ")


if __name__ == "__main__":
    unittest.main()
