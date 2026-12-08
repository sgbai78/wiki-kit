# 프로젝트 핸드북 + 위키 키트 (Claude Code용)

개발하면서 LLM과 함께 쌓은 정리 안 된 md 메모를 **사람이 읽는 백과사전형 핸드북**으로 정리하는 Claude Code 설정 묶음이다.
정리가 끝난 원본은 아카이브로 보내고, 그 다음부터는 핸드북을 기준 문서로 쓴다. 에이전트용 위키는 핸드북에서 자동으로 만들어진다.

Anthropic의 [knowledge-wiki quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/managed-agents/knowledge-wiki)에서 아이디어를 가져왔다 (출처 붙이기, 충돌 보존, 추출 → 검증 → 정리 단계). 별도 API나 클라우드 없이 Claude Code 안에서 돌아가게 바꿨다.

## 빠른 시작

**필요한 것:** Claude Code (CLI, 데스크톱 앱, IDE 확장 중 하나), Python 3, git

명령은 두 종류다. **터미널**에서 치는 셸 명령과, **Claude Code 채팅창**에서 치는 `/` 명령(스킬)이다.

### 처음 한 번 (프로젝트마다)

| 순서 | 어디서 | 명령 | 하는 일 |
|---|---|---|---|
| 1 | 터미널 | `git clone https://github.com/sgbai78/wiki-kit.git ~/tools/wiki-kit` | 키트 받기 (PC에 한 번만) |
| 2 | 터미널 | `~/tools/wiki-kit/install.sh ~/work/my-project` | 프로젝트에 설치 |
| 3 | 터미널 | `cd ~/work/my-project && claude` | 프로젝트에서 Claude Code 열기 (앱이면 프로젝트 폴더를 연다) |
| 4 | Claude Code | `/handbook init` | 설정 질문 → 원본 정리 → 핸드북 작성 → 검토 → 승인하면 원본 아카이브, 위키 생성 |
| 5 | 터미널 | `git add -A && git commit -m "핸드북 생성"` | 커밋 (아카이브가 별도 저장소면 거기서도) |

3번에서 Claude Code는 꼭 **설치한 뒤에 새로** 연다. 이미 열려 있던 세션에서는 `/handbook` 명령이 보이지 않는다.

### 평소

| 상황 | 어디서 | 명령 |
|---|---|---|
| 핸드북을 직접 고쳤다 | Claude Code | `/wiki update` |
| `docs/inbox/`에 작업 메모가 쌓였다 | Claude Code | `/handbook absorb` |
| 상태 확인 (검사, 반영 안 된 메모 수) | Claude Code / 터미널 | `/handbook lint` / `python3 scripts/wiki/lint.py` |
| 설정 바꾸기 (원본 폴더, 아카이브 위치 등) | Claude Code | `/handbook setup` |
| 에이전트 위키를 처음부터 다시 만들기 | Claude Code | `/wiki build` |
| 키트 최신 버전 받기 | 터미널 | `cd ~/tools/wiki-kit && git pull` |

키트를 업데이트해도 이미 설치한 프로젝트에는 자동으로 반영되지 않는다. 바뀐 파일은 직접 복사한다.

## 구조

```mermaid
flowchart LR
    subgraph 처음 한 번
      O[기존 원본 메모] -->|/handbook init| H
      O -.->|승인 후 이동| A
    end
    I[docs/inbox<br/>새 작업 메모] -->|/handbook absorb| H[docs/handbook<br/>핸드북 = 기준 문서]
    I -.->|승인 후 이동| A[(아카이브<br/>폴더 또는 별도 저장소)]
    P[사람이 직접 수정] --> H
    H -->|/wiki update| W[docs/wiki<br/>에이전트 위키]
    W -.->|작업할 때 참고| S[Claude Code 세션]
    S -.->|새로 알게 된 것| I
```

| 위치 | 역할 | 누가 고치나 |
|---|---|---|
| `docs/handbook/` | **기준 문서.** 백과사전형, 다이어그램, 이미지, 상황별 안내, 각주 출처 | 사람이 직접, `/handbook absorb`, `/wiki update`(역사만) |
| `docs/wiki/` | 에이전트용. 짧은 사실 줄, 줄마다 핸드북 출처 | `/wiki update`만 |
| `docs/inbox/` | 아직 반영 안 된 작업 메모 | 사람, Claude 세션 |
| 아카이브 | 반영이 끝난 원본. 핸드북 각주가 가리키는 근거 | 스크립트만 (옮기기만 하고 내용은 안 바꿈) |

원본 내용은 LLM이 고쳐 쓰지 않는다. 옮길 때 frontmatter만 붙인다 (`date`, `archived`, `original_path`, `absorbed_into`).

## 설치

```bash
./install.sh /path/to/my-project
```

기존 파일은 덮어쓰지 않는다. `CLAUDE.md`가 있으면 안내문을 덧붙인다.

```
.claude/skills/handbook/   /handbook 명령 (init, absorb, setup, plan, lint)
.claude/skills/wiki/       /wiki 명령 (update, build, status, lint)
.claude/agents/            서브에이전트 7개: wiki-extractor, wiki-verifier, wiki-organizer,
                           handbook-writer, handbook-editor, handbook-historian, inbox-triager
scripts/wiki/manifest.py   변경 추적, 배치 나누기, 위키 초기화, 역사용 git diff
scripts/wiki/archive.py    아카이브 계획, 옮기기 (이미지 포함)
scripts/wiki/lint.py       깨진 링크, 빠진 출처, 고아 문서, inbox 상태 검사
scripts/wiki/setup.py      md 파일 후보 찾기, 설정 저장 (/handbook setup이 사용)
docs/wiki/config.json      설정 (init이 물어서 채움. 직접 고쳐도 됨)
docs/wiki/_schema.md       에이전트 위키 규칙
docs/handbook/_style.md    핸드북 문체, 형식, 출처 규칙
docs/handbook/_templates/  문서 템플릿 5종 + 완성 예시
docs/inbox/, docs/archive/ 빈 폴더
```

스크립트는 Python 3 표준 라이브러리만 쓴다.

## 설정

**직접 고칠 필요는 없다.** `/handbook init`을 처음 실행하면 설정부터 묻는다. 언제든 `/handbook setup`으로 다시 설정할 수 있다.
1. 프로젝트 안의 md 파일을 폴더별로 보여주고, 정리할 원본 폴더를 고르게 한다. 코드 폴더의 README나 루트의 README, CHANGELOG 같은 안내 문서는 기본으로 뺀다.
2. 아카이브 위치를 묻는다: 프로젝트 안 `docs/archive` 또는 별도 저장소 경로.
3. 핸드북 독자와 프로젝트 한 줄 설명을 묻는다. 설명은 README를 읽고 초안을 제안한다.
4. 답한 내용을 `docs/wiki/config.json`에 저장하고, 잡힌 파일 수를 보여준다.

직접 고치고 싶으면 `docs/wiki/config.json`을 편집한다. 키는 아래와 같다.

| 키 | 뜻 | 예 |
|---|---|---|
| `configured` | 설정을 마쳤는지. `false`면 init이 setup부터 실행한다 | `true` |
| `project` | 프로젝트 한 줄 설명 | |
| `audience` | 핸드북 독자 | "새로 합류한 백엔드 개발자" |
| `init_sources` | **처음 한 번** 정리할 기존 원본 위치 | `["docs/notes/**/*.md", "notes/**/*.md"]` |
| `inbox` | 새 메모 위치 | `["docs/inbox/**/*.md"]` |
| `sources` | 에이전트 위키의 원천. 그대로 둔다 | `["docs/handbook/**/*.md"]` |
| `archive` | 아카이브 위치. 프로젝트 밖도 된다 | `"docs/archive"` 또는 `"../myproj-archive"` |
| `archive_link_base` | 아카이브를 웹에서 볼 수 있으면 그 주소. 각주가 링크가 된다 | `"https://git.company.com/team/myproj-archive/-/blob/main"` |

**별도 아카이브 저장소를 쓰려면:**
1. 아카이브 저장소를 프로젝트 옆에 clone한다 (`../myproj-archive`).
2. setup에서 아카이브 위치를 물을 때 그 경로를 적는다.
3. 웹 주소가 있으면 `archive_link_base`에 적는다. 없으면 각주가 `원본 2026-11/x.md`처럼 링크 없는 글자로 남는다.
4. 옮긴 뒤에는 두 저장소에서 각각 커밋한다. 스크립트가 알려준다.

## 처음 한 번: `/handbook init`

1. 프로젝트에서 Claude Code를 새로 열고 `/handbook init`을 실행한다. 진행 순서는 이렇다.
   1. 설정이 안 되어 있으면 설정부터 묻는다 (위 '설정').
   2. 원본 수와 사용량을 알려주고 진행할지 묻는다.
   3. 원본에서 임시 에이전트 위키를 만든다. 사실 추출, 원본과 대조, 충돌 정리를 여기서 한다.
   4. 핸드북 문서 계획(`docs/handbook/_plan.md`)을 보여준다. 고친 뒤 다시 실행해도 된다.
   5. 문서를 작성하고, 대문, 분류, 용어집을 만든다.
   6. **검토를 요청한다.** `docs/handbook/README.md`부터 열어 확인한다.
   7. 승인하면 원본을 아카이브로 옮기고, 에이전트 위키를 핸드북 기준으로 다시 만든다.
      보류하면 원본은 그대로 남는다. 나중에 다시 실행하면 검토 단계부터 이어서 한다.
2. 커밋한다 (아카이브가 별도 저장소면 거기서도).

init은 두 번 추출한다 (원본에서 한 번, 완성된 핸드북에서 한 번). 그래서 처음에는 사용량이 크다. 원본이 많으면 setup에서 폴더를 하나만 골라 먼저 시험해 본다.

## 평소

| 상황 | 할 일 |
|---|---|
| 핸드북을 직접 고쳤다 | `/wiki update` |
| 작업 메모가 inbox에 쌓였다 | `/handbook absorb`: 분류 → 반영 계획 확인 → 작성 → **diff 검토** → 승인하면 메모를 아카이브로 옮기고 위키 갱신 |
| 지금 상태가 궁금하다 | `/handbook lint` 또는 `python3 scripts/wiki/lint.py` |
| 에이전트 위키가 꼬였다, 스키마를 바꿨다 | `/wiki build` (전체 다시 만들기) |

- Claude 세션들은 `CLAUDE.md` 규칙에 따라, 새로 알게 된 것을 `docs/inbox/YYYY-MM-DD-주제.md`로 남긴다.
- absorb에서 되돌리기를 고르면 이번에 고친 핸드북 파일만 원래대로 돌아가고, 메모는 inbox에 그대로 남는다.
- 핸드북을 직접 고친 뒤 커밋하고 `/wiki update`를 실행하면, git diff를 읽어서 사실이 바뀐 부분을 `## 역사`에 자동으로 기록한다. 커밋 메시지에 이유를 쓰면 이유도 남는다. update 후에는 다시 커밋한다.
- `/wiki update`는 LLM 서브에이전트가 바뀐 핸드북 문서만 다시 읽는 작업이다. 스크립트만으로 끝나지는 않지만, 바뀐 문서만 처리하므로 가볍다.

## 세션들이 위키를 참고하는 방식

`CLAUDE.md` 규칙에 따라 Claude Code 세션은 관련 작업 전에 아래 순서로 찾는다.
1. `docs/wiki/_index.md`의 "어디서 시작할까"를 본다.
2. 필요한 파일의 `## 현재 상태`를 읽는다.
3. 없으면 `docs/inbox/`를 검색한다.

세션은 출처를 같이 말하고, `CONFLICT`에 의존해야 하면 먼저 묻는다.
세션이 **관련 있다고 판단할 때** 읽기 때문에 매번 읽는다는 보장은 없다. 중요한 작업은 "위키 확인하고 해줘"라고 명시한다.

## 조정할 수 있는 것

| 원하는 것 | 고칠 곳 |
|---|---|
| 사용량 줄이기 | `.claude/agents/*.md`의 `model:`. 추출, 작성은 품질에 직접 영향을 주니 나머지부터 `haiku`로 |
| 병렬 실행 수, 배치 크기 | `config.json`의 `parallel`, `batch_chars` |
| 문체, 문서 형식 (BLUF, STE 규칙 포함) | `_style.md`, `_templates/`, `_templates/예시-항목.md` |
| 핸드북 분류 | `_style.md` 3장, `handbook/SKILL.md`의 plan |
| 에이전트 위키 분류 | `_schema.md` 1장 |

## 알아둘 점

- **검토는 꼭 한다.** 핸드북이 기준 문서이므로, absorb에서 LLM이 틀리게 반영하면 그게 기준이 된다. diff 검토 단계를 건너뛰지 않는다. 원본은 아카이브에 남아 있어서 각주를 따라가면 확인할 수 있다.
- **이미지:**
  - 원본이 참조하던 이미지는 핸드북에서 쓸 때 `docs/handbook/assets/`로 복사된다.
  - 아카이브로 옮길 때도 아카이브 안에 복사된다. 원래 이미지 파일은 다른 문서가 쓸 수 있으므로 지우지 않는다. 정리는 직접 한다.
  - 스크린샷은 지어내지 않고 `TODO(사람)`으로 남긴다.
- **Mermaid:** GitHub, GitLab, Obsidian, VS Code에서는 그림으로 보인다. 안 보이는 뷰어에 올릴 때는 `mermaid-cli`(`mmdc`)로 SVG로 바꾼다.
- **회사 문서:** 원본은 평소 Claude Code를 쓸 때처럼 모델에 전달된다. 회사 AI 사용 정책 안에서 쓴다. 비밀정보가 든 메모는 `exclude`로 빼 두는 게 확실하다.
- **동시 편집:** 추출 담당들이 병렬로 같은 위키 파일을 고친다. 부분 수정만 하도록 해 두었고 검증 단계에서 깨진 줄을 고치지만, `lint.py` 결과는 확인한다.
- **CI:** `python3 scripts/wiki/lint.py`는 Claude 없이 실행되므로 CI에 넣을 수 있다.
