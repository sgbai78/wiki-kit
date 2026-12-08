# 프로젝트 핸드북 키트

> **요약**
> - 이 키트는 기존 문서를 위키 형식으로 바꾼다. Claude 에이전트와 사용자가 참고하기 위해서다.
> - 위키는 두 가지로 나눠 만든다. 사용자용은 핸드북이고, 에이전트용은 에이전트 위키다.
> - 설치 후 Claude Code에서 `/handbook init`을 한 번 실행한다.
> - 이후에는 핸드북을 고치고 `/wiki update`를 실행한다.
> - **경고: 핸드북 변경 내용을 반드시 검토하십시오.** 검토하지 않으면 잘못된 내용이 기준 문서에 들어갑니다.

*이 문서는 BLUF 구조와 ASD-STE100 문장 규칙으로 썼다. 핸드북도 같은 규칙으로 작성된다.*

## 1. 이 키트는 무엇인가

이 키트는 기존 문서를 위키 형식으로 바꾸는 Claude Code 도구다. 위키는 Claude 에이전트와 사용자가 참고한다. 독자가 다르므로 위키를 두 가지로 나눠 정리한다.

### 1.1 역할

| 위키 | 독자 | 용도 | 형식 |
|---|---|---|---|
| 핸드북 (`docs/handbook/`) | 사용자 | 프로젝트를 이해하고, 절차를 따라 하고, 문제를 해결한다 | 백과사전형 문서. 다이어그램, 이미지, 상황별 안내, 각주 출처가 있다 |
| 에이전트 위키 (`docs/wiki/`) | Claude 에이전트 | 작업 전에 프로젝트의 사실, 결정, 절차를 확인한다 | 짧은 사실 목록. 사실마다 출처가 있다. 적게 읽고 찾을 수 있게 목차가 있다 |

두 위키의 관계:
- 핸드북이 기준 문서다. 사용자는 핸드북을 읽고 고친다.
- 에이전트 위키는 핸드북에서 만든다. 그래서 두 위키의 내용은 같다.
- 원본 메모(기존 문서)는 핸드북에 반영한 뒤 아카이브로 옮긴다. Claude는 원본 메모의 내용을 지우거나 고치지 않는다.

### 1.2 해결하는 문제

LLM과 함께 개발하면 md 메모가 많이 쌓인다. 이 메모에는 세 가지 문제가 있다.
- 사용자가 쓴 문서가 아니어서 읽기 어렵다.
- 같은 내용이 여러 파일에 흩어져 있다. Claude 에이전트는 매번 여러 파일을 읽어야 한다.
- 메모끼리 내용이 다르다. 어느 쪽이 맞는지 알기 어렵다.

### 1.3 동작 방식

- 이 키트는 Claude Code의 스킬과 서브에이전트로 동작한다. MCP 서버나 별도 API 키가 필요 없다.
- 프로젝트에 설치하면 Claude Code에 `/handbook`, `/wiki` 명령이 생긴다.
- Claude Code에 로그인한 계정의 사용량을 쓴다.
- 보조 스크립트 5개는 Python 3로 동작한다. 스크립트는 Claude를 호출하지 않는다.

## 2. 용어

이 문서는 아래 용어만 쓴다. 같은 대상에 다른 이름을 쓰지 않는다.

| 용어 | 뜻 | 위치 |
|---|---|---|
| 원본 메모 | 정리되지 않은 기존 문서 (md 파일) | 프로젝트 안의 여러 폴더 |
| 핸드북 | 사용자용 위키. 기준 문서다 | `docs/handbook/` |
| 에이전트 위키 | Claude 에이전트용 위키. 핸드북에서 만든다 | `docs/wiki/` |
| inbox | 핸드북에 아직 넣지 않은 새 메모 | `docs/inbox/` |
| 아카이브 | 핸드북에 넣은 뒤 옮긴 원본 메모 | `docs/archive/` 또는 별도 저장소 |
| 터미널 | 셸 명령을 입력하는 창 | |
| 채팅창 | Claude Code에서 `/` 명령을 입력하는 창 | |

## 3. 처음 시작하기

### 3.1 필요한 것

- Claude Code (CLI, 데스크톱 앱, IDE 확장 중 하나)
- Python 3
- git

### 3.2 절차

1. 터미널에서 키트를 받는다. PC마다 한 번만 한다.
   ```bash
   git clone https://github.com/sgbai78/wiki-kit.git ~/tools/wiki-kit
   ```
2. 터미널에서 프로젝트에 키트를 설치한다.
   ```bash
   ~/tools/wiki-kit/install.sh ~/work/my-project
   ```
3. 설치한 파일을 따로 커밋한다. 키트 파일이 나중의 문서 커밋에 섞이지 않게 하기 위해서다.
   ```bash
   cd ~/work/my-project
   git add .claude scripts/wiki docs CLAUDE.md
   git commit -m "chore: wiki-kit 설치"
   ```
4. 프로젝트 폴더에서 Claude Code를 새로 연다. 데스크톱 앱이면 프로젝트 폴더를 연다.
   ```bash
   claude
   ```

   > **주의: Claude Code를 새로 여십시오.** 설치 전에 연 세션은 `/handbook` 명령을 모릅니다.

5. 채팅창에 아래 명령을 입력한다.
   ```
   /handbook init
   ```
6. 질문에 답한다. 질문은 4개다: 원본 메모 폴더, 아카이브 위치, 핸드북 독자, 프로젝트 설명.

   > **주의: 처음에는 폴더 하나만 고르십시오.** `init`은 원본 메모를 두 번 읽습니다. 그래서 사용량이 큽니다.

7. 핸드북 문서 계획을 확인한다. 계획 파일은 `docs/handbook/_plan.md`다.
8. 핸드북을 검토한다. `docs/handbook/README.md`부터 연다.
9. 결과가 맞으면 "승인"을 고른다. Claude가 원본 메모를 아카이브로 옮긴다. 그 다음 에이전트 위키를 만든다.
10. Claude가 "문서 변경을 커밋할까요?"라고 묻는다. 커밋될 파일 목록을 확인하고 "커밋"을 고른다. 문서 폴더만 커밋된다. 아카이브가 별도 저장소면 그 저장소에도 커밋된다.
11. 원격 저장소에 push한다. Claude는 push하지 않는다.
    ```bash
    git push
    ```

## 4. 평소에 쓰기

| 상황 | 위치 | 명령 |
|---|---|---|
| 핸드북을 고쳤을 때 | 채팅창 | `/wiki update` |
| 새 문서를 추가할 때 | `docs/inbox/` → 채팅창 | 파일을 넣고 `/handbook absorb` |
| 상태 확인 방법 | 채팅창 | `/handbook lint` |
| 상태 확인 방법 (Claude 없이) | 터미널 | `python3 scripts/wiki/lint.py` |
| 설정 변경 방법 | 채팅창 | `/handbook setup` |
| 에이전트 위키를 다시 만들 때 | 채팅창 | `/wiki build` |
| 키트 새 버전 받는 방법 | 터미널 | `cd ~/tools/wiki-kit && git pull` |

### 4.1 새 문서를 핸드북에 넣기

새 문서는 핸드북에 바로 넣지 않는다. 먼저 inbox에 넣는다. Claude가 inbox의 문서를 읽고 알맞은 핸드북 문서에 나눠 넣는다.

1. 새 문서를 `docs/inbox/` 폴더에 넣는다.
   - 형식: md 파일. 정리되지 않은 메모여도 된다.
   - 파일 이름: `YYYY-MM-DD-주제.md`. 예: `2026-12-08-세션-TTL-변경.md`
   - 문서 하나에 주제가 여러 개 있어도 된다. Claude가 주제별로 나눈다.
   - 이미지가 있으면 문서 안에 상대 경로로 링크한다. 예: `![로그인 화면](img/login.png)`
2. Claude 에이전트도 작업 중에 알게 된 내용을 inbox에 넣는다. 이 규칙은 설치할 때 `CLAUDE.md`에 들어간다.
3. 메모가 몇 개 쌓이면 채팅창에 아래 명령을 입력한다. 메모마다 실행하지 않아도 된다.
   ```
   /handbook absorb
   ```
4. 반영 계획을 확인한다. 계획에는 고칠 문서, 새 문서, 넣지 않을 메모가 있다.
5. 터미널에서 변경 내용을 검토한다.
   ```bash
   git diff docs/handbook
   ```
6. 결과가 맞으면 "승인"을 고른다. Claude가 메모를 아카이브로 옮긴다. 그 다음 에이전트 위키를 고친다.
7. 결과가 틀리면 "되돌리기"를 고른다. Claude가 핸드북을 원래대로 되돌린다. 메모는 inbox에 남는다.
8. 승인했으면 Claude가 "문서 변경을 커밋할까요?"라고 묻는다. "커밋"을 고른다.

> **참고: 핸드북 문서 하나를 직접 고치는 경우는 4.2를 따르십시오.** inbox는 여러 문서에 걸친 내용이나, 어디에 넣을지 모르는 내용에 씁니다.

### 4.2 핸드북을 직접 고치기

1. 핸드북 문서를 고친다.
2. 터미널에서 핸드북 폴더만 커밋한다. 커밋 메시지에 바꾼 이유를 쓴다. 이유는 역사 항목에 들어간다.
   ```bash
   git commit -m "세션 TTL을 60분으로 변경: 모바일 재로그인 불만" -- docs/handbook
   ```
   이 단계는 건너뛰어도 된다. 커밋하지 않은 변경도 역사에 기록된다. 이때 근거는 "직접 수정"으로 남는다.
3. 채팅창에 아래 명령을 입력한다.
   ```
   /wiki update
   ```
4. 문서의 `## 역사`에 추가된 항목을 확인한다. Claude가 git diff를 읽고 사실이 바뀐 부분만 기록한다. 오타 수정과 문장 다듬기는 기록하지 않는다.
5. Claude가 "문서 변경을 커밋할까요?"라고 묻는다. "커밋"을 고른다.

`## 역사` 항목의 예:

```markdown
- **2026-12-08**: 세션 TTL이 30분에서 60분으로 바뀌었다. (커밋 a1b2c3d: 세션 TTL을 60분으로 변경: 모바일 재로그인 불만)
```

> **참고: `## 역사`를 직접 쓴 문서는 자동 기록을 건너뜁니다.** 같은 내용이 두 번 기록되지 않게 하기 위해서입니다.

### 4.3 코드 이력과 문서 이력 나누기

코드와 핸드북을 같은 저장소에서 고치면 이력이 섞인다. 이 키트는 문서 변경을 별도 커밋으로 나눈다.

- `/handbook init`, `/handbook absorb`, `/wiki update`, `/wiki build`가 끝나면 Claude가 커밋할지 묻는다.
- 커밋에는 문서 폴더만 들어간다: `docs/handbook/`, `docs/wiki/`, `docs/inbox/`, 프로젝트 안의 아카이브.
- 작업 중인 코드 변경은 커밋에 들어가지 않는다. 스테이징한 코드 변경도 스테이징 상태로 남는다.
- 커밋 메시지는 `docs(wiki):`로 시작한다. 예: `docs(wiki): 메모 3개 반영 — 세션 TTL, 배포 절차`

이력을 볼 때는 아래 명령으로 나눠 본다.

1. 문서 커밋을 빼고 본다.
   ```bash
   git log --oneline --invert-grep --grep="^docs(wiki)"
   ```
2. 문서 커밋만 본다.
   ```bash
   git log --oneline --grep="^docs(wiki)"
   ```
3. 코드 폴더의 이력만 본다.
   ```bash
   git log --oneline -- src/
   ```

자주 쓰면 git alias로 등록한다.
```bash
git config alias.lc 'log --oneline --invert-grep --grep=^docs(wiki)'
```

> **참고: 커밋 질문을 끄려면 `config.json`의 `commit_mode`를 바꾸십시오.** `ask`는 묻고, `always`는 묻지 않고 커밋하고, `never`는 커밋하지 않습니다.

> **참고: 이력을 저장소 단위로 완전히 나누려면 `docs/`를 별도 저장소로 만들고 git submodule로 연결하십시오.** 경로가 같아서 키트는 그대로 동작합니다. 단점이 있습니다. 코드와 문서를 한 커밋으로 묶을 수 없고, 팀원이 submodule 사용법을 알아야 합니다.

> **참고:** 키트의 새 버전은 설치한 프로젝트에 자동으로 들어가지 않습니다. 바뀐 파일을 직접 복사하십시오.

## 5. 구조

```mermaid
flowchart LR
    O[원본 메모] -->|/handbook init| H[핸드북]
    I[inbox] -->|/handbook absorb| H
    O -.->|승인 후| A[(아카이브)]
    I -.->|승인 후| A
    P[사용자] -->|직접 수정| H
    H -->|/wiki update| W[에이전트 위키]
    W -.->|참고| S[Claude 에이전트]
    S -.->|새 메모| I
```

| 위치 | 역할 | 수정하는 주체 |
|---|---|---|
| 핸드북 | 기준 문서. 다이어그램, 이미지, 각주 출처가 있다 | 사용자, `/handbook absorb`, `/wiki update` (역사만) |
| 에이전트 위키 | 짧은 사실 목록. 사실마다 핸드북 출처가 있다 | `/wiki update`만 |
| inbox | 새 메모 | 사용자, Claude 에이전트 |
| 아카이브 | 원본 메모. 핸드북 각주가 이 파일을 가리킨다 | 스크립트만 |

Claude는 원본 메모의 내용을 고치지 않는다. 옮길 때 frontmatter만 붙인다. frontmatter 항목은 `date`, `archived`, `original_path`, `absorbed_into`다.

## 6. 설치되는 파일

`install.sh`는 아래 파일을 프로젝트에 복사한다. 이미 있는 파일은 덮어쓰지 않는다. `CLAUDE.md`에는 안내문을 덧붙인다.

| 파일 | 역할 |
|---|---|
| `.claude/skills/handbook/` | `/handbook` 명령: init, absorb, setup, plan, lint |
| `.claude/skills/wiki/` | `/wiki` 명령: update, build, status, lint |
| `.claude/agents/` | 서브에이전트 7개 |
| `scripts/wiki/manifest.py` | 바뀐 파일을 찾는다. 파일을 배치로 나눈다. 역사용 git diff를 만든다 |
| `scripts/wiki/archive.py` | 원본 메모를 아카이브로 옮긴다. 이미지도 복사한다 |
| `scripts/wiki/lint.py` | 깨진 링크, 빠진 출처, 고아 문서를 찾는다 |
| `scripts/wiki/setup.py` | md 파일 후보를 찾는다. 설정을 저장한다 |
| `scripts/wiki/commit.py` | 문서 폴더만 골라 커밋한다 |
| `docs/wiki/config.json` | 설정 파일 |
| `docs/wiki/_schema.md` | 에이전트 위키 규칙 |
| `docs/handbook/_style.md` | 핸드북 문체 규칙. BLUF와 STE 규칙이 들어 있다 |
| `docs/handbook/_templates/` | 문서 템플릿 5개, 완성 예시 1개 |
| `docs/inbox/`, `docs/archive/` | 빈 폴더 |

## 7. 설정

`config.json`을 직접 고치지 않아도 된다. `/handbook init`이 처음에 질문으로 설정한다. 설정을 바꾸려면 `/handbook setup`을 실행한다.

직접 고치려면 `docs/wiki/config.json`을 연다. 키는 아래와 같다.

| 키 | 뜻 | 예 |
|---|---|---|
| `configured` | 설정 완료 여부. `false`면 `init`이 설정 질문부터 한다 | `true` |
| `project` | 프로젝트 설명 한 줄 | |
| `audience` | 핸드북 독자 | `"새로 합류한 백엔드 개발자"` |
| `init_sources` | `init`이 읽을 원본 메모 위치 | `["docs/notes/**/*.md"]` |
| `inbox` | inbox 위치 | `["docs/inbox/**/*.md"]` |
| `sources` | 에이전트 위키를 만들 문서. 바꾸지 않는다 | `["docs/handbook/**/*.md"]` |
| `archive` | 아카이브 위치. 프로젝트 밖이어도 된다 | `"../myproj-archive"` |
| `archive_link_base` | 아카이브의 웹 주소. 있으면 각주가 링크가 된다 | `"https://git.company.com/..."` |
| `commit_mode` | 문서 커밋 방식: `ask` (묻는다), `always` (묻지 않고 커밋), `never` (커밋하지 않음) | `"ask"` |
| `commit_prefix` | 문서 커밋 메시지의 접두어 | `"docs(wiki)"` |

### 7.1 별도 저장소를 아카이브로 쓰기

1. 아카이브 저장소를 프로젝트 옆 폴더에 clone한다.
   ```bash
   git clone <아카이브 저장소 주소> ../myproj-archive
   ```
2. 설정 질문에서 아카이브 위치로 `../myproj-archive`를 입력한다.
3. 웹 주소가 있으면 `archive_link_base`에 입력한다. 웹 주소가 없으면 각주는 링크 없는 글자로 남는다.
4. 커밋 질문에서 "커밋"을 고르면 두 저장소에 각각 커밋된다. push는 두 저장소에서 각각 한다.

## 8. Claude 에이전트이 에이전트 위키를 읽는 순서

설치 후 `CLAUDE.md`에 규칙이 들어간다. Claude 에이전트은 이 규칙에 따라 아래 순서로 찾는다.

1. `docs/wiki/_index.md`의 "어디서 시작할까"를 읽는다.
2. 필요한 파일의 `## 현재 상태`를 읽는다.
3. 에이전트 위키에 없으면 inbox를 검색한다.

Claude 에이전트은 출처를 같이 말한다. `CONFLICT` 표시가 있는 사실에 의존해야 하면, 진행하기 전에 사용자에게 묻는다.

> **참고: 중요한 작업에서는 "위키를 확인하고 진행해"라고 입력하십시오.** Claude 에이전트은 관련이 있다고 판단할 때만 에이전트 위키를 읽습니다.

## 9. 조정

| 할 일 | 고칠 파일 |
|---|---|
| 사용량 줄이기 | `.claude/agents/*.md`의 `model:` 값. 추출과 작성 에이전트는 바꾸지 않는다 |
| 병렬 수 바꾸기 | `config.json`의 `parallel` |
| 배치 크기 바꾸기 | `config.json`의 `batch_chars` |
| 문체 바꾸기 | `_style.md`, `_templates/` |
| 핸드북 분류 바꾸기 | `_style.md` 3장, `handbook/SKILL.md`의 plan |
| 에이전트 위키 분류 바꾸기 | `_schema.md` 1장 |

## 10. 주의 사항

> **경고: 핸드북 변경 내용을 반드시 검토하십시오.** 핸드북은 기준 문서입니다. Claude가 잘못 쓴 내용을 승인하면, 그 내용이 기준이 됩니다.

> **경고: 비밀정보가 있는 메모는 설정에서 제외하십시오.** Claude Code는 원본 메모를 모델에 보냅니다. 회사의 AI 사용 정책을 따르십시오.

> **주의: 커밋 질문에서 "커밋하지 않음"을 골랐으면 직접 커밋하십시오.** 역사 기록은 마지막 문서 커밋 이후의 git diff를 기준으로 합니다. 커밋하지 않고 다시 고치면 역사가 빠질 수 있습니다.

> **주의: `lint.py` 결과를 확인하십시오.** 추출 에이전트들은 같은 파일을 동시에 고칩니다. 그래서 내용이 빠질 수 있습니다.

- **이미지.** Claude는 원본 메모의 이미지를 `docs/handbook/assets/`에 복사한다. 아카이브에도 복사한다. 원래 이미지 파일은 지우지 않는다.
- **스크린샷.** Claude는 스크린샷을 만들지 않는다. 대신 `TODO(사람)` 표시를 남긴다. 사용자가 이 표시를 보고 스크린샷을 넣는다.
- **Mermaid.** GitHub, GitLab, Obsidian, VS Code는 Mermaid를 그림으로 보여준다. 다른 뷰어에서는 `mmdc`로 SVG 파일을 만든다.
- **CI.** `lint.py`는 Claude 없이 실행된다. CI에 넣을 수 있다.

## 11. 출처

이 키트는 Anthropic의 [knowledge-wiki quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/managed-agents/knowledge-wiki)에서 방법을 가져왔다. 가져온 방법은 3가지다: 사실마다 출처 붙이기, 충돌 보존하기, 추출 → 검증 → 정리 순서. 이 키트는 별도 API 없이 Claude Code 안에서 실행된다.
