# 프로젝트 핸드북 키트

> **요약**
> - 이 키트는 흩어진 md 메모를 핸드북 하나로 정리한다. 사용자와 Claude 에이전트가 같은 핸드북을 읽는다.
> - 에이전트는 스크립트가 만든 목차(`_toc.md`)에서 문서를 고르고, 필요한 절만 읽는다.
> - 설치 후 Claude Code에서 `/handbook init`을 한 번 실행한다.
> - 이후에는 새 메모를 `docs/inbox/`에 넣거나 핸드북을 직접 고친 뒤 `/handbook update`를 실행한다.
> - **경고: 핸드북 변경 내용을 반드시 검토하십시오.** 검토하지 않으면 잘못된 내용이 기준 문서에 들어갑니다.

*이 문서는 BLUF 구조와 ASD-STE100 문장 규칙으로 썼다. 핸드북도 같은 규칙으로 작성된다.*

## 1. 키트 소개

이 키트는 프로젝트 문서를 위키 방식으로 관리하는 Claude Code 도구다. 위키 방식은 주제별로 나눈 작은 문서, 문서 사이의 링크, 자동 목차, 새 메모를 조금씩 반영하는 흐름을 말한다. 이렇게 관리하는 문서를 핸드북이라고 부른다. 핸드북은 프로젝트의 기준 문서이고, 사용자와 Claude 에이전트가 같이 읽는다.

### 1.1 역할

| 위치 | 독자 | 용도 |
|---|---|---|
| 핸드북 (`docs/handbook/`) | 사용자, Claude 에이전트 | 프로젝트를 이해하고, 절차를 따라 하고, 문제를 해결한다. 다이어그램, 상황별 안내, 각주 출처가 있다 |
| 목차 (`docs/handbook/_toc.md`) | Claude 에이전트 | 문서마다 경로, 제목, 한 줄 요약, 다른 이름을 한 줄로 보여준다. 스크립트가 문서의 frontmatter로 만든다 |
| inbox (`docs/inbox/`) | Claude 에이전트, 사용자 | 아직 핸드북에 넣지 않은 새 메모를 모은다 |
| 아카이브 | 사람 | 핸드북에 넣은 뒤 옮긴 원본 메모. 핸드북 각주가 이 파일을 가리킨다 |

- 원본 메모는 핸드북에 반영한 뒤 아카이브로 옮긴다. Claude는 원본 메모의 내용을 지우거나 고치지 않는다.

### 1.2 해결하는 문제

LLM과 함께 개발하면 md 메모가 많이 쌓인다. 이 메모에는 세 가지 문제가 있다.
- 사용자가 쓴 문서가 아니어서 읽기 어렵다.
- 같은 내용이 여러 파일에 흩어져 있다. Claude 에이전트는 매번 여러 파일을 읽어야 한다.
- 메모끼리 내용이 다르다. 어느 쪽이 맞는지 알기 어렵다.

### 1.3 동작 방식

- 이 키트는 Claude Code의 스킬과 서브에이전트로 동작한다. MCP 서버나 별도 API 키가 필요 없다.
- 프로젝트에 설치하면 Claude Code에 `/handbook` 명령이 생긴다.
- Claude Code에 로그인한 계정의 사용량을 쓴다.
- 보조 스크립트는 Python 3 표준 라이브러리로 동작한다. 스크립트는 Claude를 호출하지 않는다.

## 2. 용어

이 문서는 아래 용어만 쓴다. 같은 대상에 다른 이름을 쓰지 않는다.

| 용어 | 뜻 | 위치 |
|---|---|---|
| 원본 메모 | 정리되지 않은 기존 문서 (md 파일) | 프로젝트 안의 여러 폴더 |
| 핸드북 | 기준 문서. 사용자와 Claude 에이전트가 읽는다 | `docs/handbook/` |
| 목차 | 문서 frontmatter로 만든 한 줄 목록 | `docs/handbook/_toc.md` |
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
   git add .claude scripts/handbook docs CLAUDE.md
   git commit -m "chore: 핸드북 키트 설치"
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

   > **주의: 처음에는 폴더 하나만 고르십시오.** `init`은 원본 메모를 모두 읽고, 핸드북 문서를 여러 편 씁니다. 그래서 사용량이 큽니다.

7. 핸드북 문서 계획을 확인한다. 계획 파일은 `docs/handbook/_plan.md`다. 계획에는 주제마다 그 주제를 맡는 문서가 하나씩 정해져 있다.
8. 핸드북을 검토한다. `docs/handbook/README.md`부터 연다. 작성 에이전트는 원본의 "미구현", "예정" 같은 서술을 현재 코드와 대조한다. 코드로 확인한 사실은 각주에 `코드 확인`으로 표시된다.
9. 결과가 맞으면 "승인"을 고른다. Claude가 원본 메모를 아카이브로 옮긴다.
10. Claude가 저장소에서 옮긴 원본의 옛 경로를 찾는다. 코드 주석이나 README가 옛 경로를 가리키면 목록을 보여주고 고칠지 묻는다. 핸드북 밖 파일의 수정은 문서 커밋과 따로 커밋한다.
11. Claude가 "문서 변경을 커밋할까요?"라고 묻는다. 커밋될 파일 목록을 확인하고 "커밋"을 고른다. 문서 폴더와 옮겨진 원본의 삭제만 커밋된다. 아카이브가 별도 저장소면 그 저장소에도 커밋된다.
12. 원격 저장소에 push한다. Claude는 push하지 않는다.
    ```bash
    git push
    ```

`init`이 중간에 멈췄으면 `/handbook init`을 다시 실행한다. 아직 쓰지 않은 문서부터 이어서 쓴다.

## 4. 평소에 쓰기

| 상황 | 위치 | 명령 |
|---|---|---|
| 새 메모를 반영하는 방법 | `docs/inbox/` → 채팅창 | 파일을 넣고 `/handbook update` |
| 직접 고친 문서와 넣은 이미지를 정리하는 방법 | 채팅창 | `/handbook update` |
| 직접 고친 문서와 넣은 이미지를 정리하는 방법 (Claude 없이) | 터미널 | `python3 scripts/handbook/toc.py` 후 `python3 scripts/handbook/lint.py` |
| 상태를 확인하는 방법 (고치지 않음) | 채팅창 | `/handbook lint` |
| 상태를 확인하는 방법 (Claude 없이) | 터미널 | `python3 scripts/handbook/lint.py` |
| 확인한 뒤에 근거 코드가 바뀐 문서를 찾는 방법 | 터미널 | `python3 scripts/handbook/stale.py` |
| 설정을 바꾸는 방법 | 채팅창 | `/handbook setup` |
| 키트 새 버전을 받는 방법 | 터미널 | [4.4](#44-키트-새-버전-받기) |
| 새 작성 규칙을 이미 쓴 문서에 적용하는 방법 | 채팅창 | `/handbook restyle` |
| 설치된 키트 버전을 확인하는 방법 | 터미널 | `python3 scripts/handbook/lint.py`의 '키트' 항목 |

### 4.1 새 메모를 핸드북에 넣기

새 메모는 핸드북에 바로 넣지 않는다. 먼저 inbox에 넣는다. Claude가 inbox의 메모를 읽고 알맞은 핸드북 문서에 나눠 넣는다.

1. 새 메모를 `docs/inbox/` 폴더에 넣는다.
   - 형식: md 파일. 정리되지 않은 메모여도 된다.
   - 파일 이름: `YYYY-MM-DD-주제.md`. 예: `2026-12-08-세션-TTL-변경.md`
   - 메모 하나에 주제가 여러 개 있어도 된다. Claude가 주제별로 나눈다.
   - 이미지가 있으면 메모 안에 상대 경로로 링크한다. 예: `![로그인 화면](img/login.png)`
2. Claude 에이전트도 작업 중에 알게 된 내용 가운데, 나중에 다시 겪거나, 다시 결정하거나, 다시 쓸 수 있는 것을 inbox에 넣는다. 디버깅·검증 방법 같은 노하우도 넣는다. 우리 코드에서 고쳐져 다시 겪지 않는 버그는 넣지 않는다. 에이전트는 기능 커밋을 만든 바로 다음에 그 메모만 따로 커밋한다. 이 규칙은 설치할 때 `CLAUDE.md`에 들어간다.
3. 메모가 몇 개 쌓이면 채팅창에 아래 명령을 입력한다. 메모마다 실행하지 않아도 된다. 예전 이름인 `/handbook absorb`도 같은 일을 한다.
   ```
   /handbook update
   ```
4. 반영 계획을 확인한다. 계획에는 고칠 문서, 새 문서, 넣지 않을 메모가 있다. 같은 사실은 한 문서에만 배정된다.
5. 터미널에서 변경 내용을 검토한다. 한글 파일 이름이 `\352\260\200`처럼 나오면 `git config core.quotepath false`를 한 번 실행한다.
   ```bash
   git diff docs/handbook
   ```
6. 결과가 맞으면 "승인"을 고른다. Claude가 메모를 아카이브로 옮긴다.
7. 결과가 틀리면 "되돌리기"를 고른다. Claude가 핸드북을 원래대로 되돌린다. 메모는 inbox에 남는다.
8. 승인했으면 Claude가 "문서 변경을 커밋할까요?"라고 묻는다. "커밋"을 고른다.

> **참고: 핸드북 문서 하나를 직접 고치는 경우는 4.2를 따르십시오.** inbox는 여러 문서에 걸친 내용이나, 어디에 넣을지 모르는 내용에 씁니다.

### 4.2 핸드북을 직접 고치기

핸드북은 현재 상태만 설명한다. `## 역사` 절은 쓰지 않는다. 바뀌기 전의 내용은 아카이브 원본과 git 기록에 남는다.

1. 핸드북 문서를 고친다. 사실이 바뀌었으면 `_style.md` 8장의 기준을 따른다.
   - 지금도 마주칠 수 있는 이전 동작(옛 버전 기기, 남아 있는 데이터)은 관련 절이나 `## 주의 사항`에 쓴다.
   - 바꾼 이유는 결정기록 문서에 쓴다.
   - 그 밖의 이전 내용은 지운다.
2. 채팅창에 아래 명령을 입력한다. inbox에 메모가 없으면 Claude는 에이전트를 부르지 않고 스크립트로만 마무리한다.
   ```
   /handbook update
   ```
   - Claude가 목차를 다시 만든다. 문서가 쓰는 이미지는 `docs/handbook/assets/<문서 이름>/`으로 옮기고 링크를 고친다. `image.png`처럼 자동으로 붙은 파일 이름은 대체 텍스트로 바꾼다.
   - Claude가 검사를 실행하고 frontmatter 오류, 빠진 frontmatter 항목, 고아 문서를 고친다. 본문을 고친 문서는 `updated`를 오늘 날짜로 바꾼다. 깨진 링크와 같은 절 경고는 고치지 않고 보여준다.
   - Claude가 대문의 "아직 확인되지 않은 것"을 본문과 대조하고, 이미 해결된 항목을 지운다. "상황별로 찾기" 표가 15줄을 넘거나 형식이 다르면 고친다.
   - 어느 문서도 쓰지 않는 이미지가 있으면 지울지 묻는다.
   - 마지막으로 문서 변경을 커밋할지 묻는다.
3. Claude 없이 마무리하려면 터미널에서 목차 명령, 검사 명령, 커밋 명령을 차례로 실행한다. 커밋 메시지에 바꾼 이유를 쓴다. 커밋 명령은 새 문서와 옮긴 이미지까지 문서 변경만 커밋하고, 메시지 앞에 `commit_prefix`를 붙인다. 터미널이 아닌 곳에서 `toc.py`를 실행하면 쓰지 않는 이미지를 묻지 않고 목록만 보여준다.
   ```bash
   python3 scripts/handbook/toc.py
   python3 scripts/handbook/lint.py
   python3 scripts/handbook/commit.py run -m "세션 TTL을 60분으로 변경"
   ```

### 4.3 코드 이력과 문서 이력 나누기

코드와 핸드북을 같은 저장소에서 고치면 이력이 섞인다. 이 키트는 문서 변경을 별도 커밋으로 나눈다.

- `/handbook init`, `/handbook update`가 끝나면 Claude가 커밋할지 묻는다.
- 커밋에는 문서 폴더(`docs/handbook/`, `docs/inbox/`, 프로젝트 안의 아카이브)와, 아카이브로 옮겨져 사라진 원본 메모만 들어간다.
- 작업 중인 코드 변경은 커밋에 들어가지 않는다. 스테이징한 코드 변경도 스테이징 상태로 남는다.
- 같은 문서 폴더를 다른 작업이 고치고 있으면, Claude가 이번 작업의 파일만 골라 커밋한다. 아카이브가 별도 저장소면 그 저장소에서도 이번 작업이 옮긴 파일만 고른다.
- 커밋 메시지는 `docs(handbook):`로 시작한다. 예: `docs(handbook): 메모 3개 반영 — 세션 TTL, 배포 절차`
- 커밋 메시지 머리말을 쓰지 않는 프로젝트는 `_config.json`의 `commit_prefix`를 빈 문자열(`""`)로 둔다. 이때는 아래 3번처럼 경로로 이력을 나눠 본다. 예: `git log --oneline -- docs/`

이력을 볼 때는 아래 명령으로 나눠 본다.

1. 문서 커밋을 빼고 본다.
   ```bash
   git log --oneline --invert-grep --grep="^docs(handbook)"
   ```
2. 문서 커밋만 본다.
   ```bash
   git log --oneline --grep="^docs(handbook)"
   ```
3. 코드 폴더의 이력만 본다.
   ```bash
   git log --oneline -- src/
   ```

자주 쓰면 git alias로 등록한다.
```bash
git config alias.lc 'log --oneline --invert-grep --grep=^docs(handbook)'
```

> **참고: 커밋 질문을 끄려면 `_config.json`의 `commit_mode`를 바꾸십시오.** `ask`는 묻고, `always`는 묻지 않고 커밋하고, `never`는 커밋하지 않습니다.

> **참고: 이력을 저장소 단위로 완전히 나누려면 `docs/`를 별도 저장소로 만들고 git submodule로 연결하십시오.** 경로가 같아서 키트는 그대로 동작합니다. 단점이 있습니다. 코드와 문서를 한 커밋으로 묶을 수 없고, 팀원이 submodule 사용법을 알아야 합니다.

### 4.4 키트 새 버전 받기

키트를 갱신하려면 설치 명령을 다시 실행한다. `/handbook update`는 키트를 설치하지 않는다. 설치 명령은 키트 저장소의 경로를 사용자 홈의 `.wiki-kit.json`에 적어 둔다. 그 저장소에 설치된 버전보다 새 버전이 있으면 `lint.py`와 `/handbook update`가 설치 명령을 알려 준다. 프로젝트에서 고치지 않은 키트 파일은 새 버전으로 바뀐다. 프로젝트에서 고친 파일은 그대로 남고, 새 버전이 옆에 `<파일>.kit-new`로 생긴다.

1. 키트를 최신으로 받는다.
   ```bash
   cd ~/tools/wiki-kit && git pull
   ```
2. 프로젝트에 설치 명령을 다시 실행한다.
   ```bash
   ~/tools/wiki-kit/install.sh ~/work/my-project
   ```
   **확인:** 바뀐 파일 목록과, 설치된 버전 이후의 키트 변경 내역(`CHANGELOG.md`)이 출력된다.
3. `.kit-new` 파일이 있으면 원래 파일과 비교한다. 필요한 부분을 원래 파일로 옮기고 `.kit-new` 파일을 지운다.
4. 출력 끝에 "이미 쓴 문서에 적용할 작성 규칙"이 있으면 채팅창에서 아래 명령을 실행한다. 설치 명령이 그 규칙을 `docs/handbook/_restyle.json`에 적어 두었으므로 규칙 번호는 쓰지 않는다. 특정 규칙만 다시 적용하려면 `/handbook restyle 1.8`처럼 번호를 붙인다.
   ```
   /handbook restyle
   ```
5. 키트 파일을 문서 변경과 따로 커밋한다.
   ```bash
   git add .claude scripts/handbook docs/handbook/_config.json docs/handbook/_style.md docs/handbook/_templates CLAUDE.md
   git add docs/handbook/가이드/핸드북을-관리하는-방법.md  # 이 문서를 지우지 않았을 때만
   git add docs/handbook/_restyle.json  # 파일이 생겼을 때만
   git commit -m "chore: 핸드북 키트 갱신"
   ```

설치 명령은 `scripts/handbook/kit-manifest.json`에 지난번에 적용한 키트 파일의 해시를 기록한다. 다시 실행하면 파일마다 아래처럼 처리한다.

| 프로젝트 파일의 상태 | 처리 |
|---|---|
| 없음 | 새로 복사한다 |
| 지난번에 적용한 키트 내용과 같음 (고치지 않음) | 새 버전으로 바꾼다 |
| 프로젝트에서 고쳤고, 키트도 바뀜 | 그대로 두고 `<파일>.kit-new`를 만든다 |
| 프로젝트에서 고쳤고, 키트는 바뀌지 않음 | 그대로 둔다 |
| 키트에서 빠졌고, 프로젝트에서 고치지 않음 | 지운다 |

- `CLAUDE.md`는 "## 프로젝트 문서" 절만 같은 기준으로 처리한다. 고친 절이면 새 버전이 `CLAUDE.md.kit-new`에 생긴다.
- `_config.json`은 바꾸지 않는다. 키트에 새 설정 키가 생기면 그 키만 기본값으로 더한다.
- 기록 파일이 없는 프로젝트(이 기능 전에 설치한 프로젝트)는 키트와 다른 파일을 모두 "프로젝트에서 고친 파일"로 본다.

## 5. 구조

```mermaid
flowchart LR
    O[원본 메모] -->|/handbook init| H[핸드북]
    I[inbox] -->|/handbook update| H
    O -.->|승인 후| A[(아카이브)]
    I -.->|승인 후| A
    P[사용자] -->|직접 수정| H
    H -->|toc.py| T[목차 _toc.md]
    T -.->|문서 고르기| S[Claude 에이전트]
    H -.->|필요한 절만 읽기| S
    S -.->|새 메모| I
```

| 위치 | 역할 | 수정하는 주체 |
|---|---|---|
| 핸드북 | 기준 문서. 다이어그램, 이미지, 각주 출처가 있다 | 사용자, `/handbook init`, `/handbook update` |
| 목차 | 문서마다 한 줄. 에이전트가 문서를 고를 때 이 파일만 읽는다 | `toc.py`만 |
| inbox | 새 메모 | 사용자, Claude 에이전트 |
| 아카이브 | 원본 메모. 핸드북 각주가 이 파일을 가리킨다 | 스크립트만 |

Claude는 원본 메모의 내용을 고치지 않는다. 옮길 때 frontmatter만 붙인다. frontmatter 항목은 `date`, `archived`, `original_path`, `absorbed_into`다.

## 6. 설치되는 파일

`install.sh`는 아래 파일을 프로젝트에 복사한다. `CLAUDE.md`에는 안내문(`template/CLAUDE.handbook.md`)을 덧붙인다. 다시 실행하면 [4.4](#44-키트-새-버전-받기)의 기준으로 갱신한다.

| 파일 | 역할 |
|---|---|
| `.claude/skills/handbook/` | `/handbook` 명령: init, update, restyle, setup, plan, lint |
| `.claude/agents/handbook-writer.md` | 문서 한 편을 쓰거나 고친다. init에서는 원본을 코드와 대조한다 |
| `.claude/agents/inbox-triager.md` | 메모의 주제를 나누고, 주제마다 맡을 문서를 정한다 |
| `.claude/agents/handbook-editor.md` | 대문, 분류 목차, 용어집, `_toc.md`를 만들고 링크를 정리한다 |
| `scripts/handbook/toc.py` | 문서 frontmatter로 `_toc.md`를 만들고, 이미지를 정리한다. `--check`는 최신 여부만 검사한다 |
| `scripts/handbook/lint.py` | 깨진 링크, YAML로 읽히지 않는 frontmatter, 빠진 출처, 정의가 없거나 쓰이지 않는 각주, 고아 문서, 오래된 목차, 없는 절을 가리키는 링크, 두 문서에 있는 같은 절차, 자리가 틀리거나 쓰이지 않는 이미지, GitHub에서 보이지 않는 알림 상자, 너무 긴 `summary`·`tags`·첫 문단, 대문에 남은 해결된 질문, 너무 길거나 형식이 다른 대문의 "상황별로 찾기" 표를 찾는다. 근거 코드가 바뀐 문서의 수도 알린다 |
| `scripts/handbook/stale.py` | 각주의 `코드 확인` 날짜 뒤에 바뀌거나 없어진 근거 파일을 찾는다. 문서 경로를 주면 각주별로 보여준다. 근거 파일은 프로젝트와 그 옆 폴더의 git 저장소에서 찾는다 |
| `scripts/handbook/alerts.py` | 알림 상자의 제목을 `> [!WARNING]` 다음 줄로 내린다. 형식만 바꾼 커밋으로 따로 남긴다 |
| `scripts/handbook/assets.py` | 문서가 쓰는 이미지를 `assets/<문서 이름>/`으로 옮긴다. `--apply --delete-unused`는 쓰지 않는 이미지를 지운다 |
| `scripts/handbook/footnotes.py` | 각주 번호를 본문 순서대로 다시 매긴다. 번호만 바꾼 커밋으로 따로 남긴다 |
| `scripts/handbook/archive.py` | 원본 메모를 아카이브로 옮긴다. 이미지도 복사한다 |
| `scripts/handbook/commit.py` | 문서 변경만 골라 커밋한다 |
| `scripts/handbook/setup.py` | md 파일 후보를 찾는다. 설정을 저장한다 |
| `scripts/handbook/config.py` | 다른 스크립트가 같이 쓰는 설정 읽기 |
| `scripts/handbook/kit-manifest.json` | 설치한 키트 버전과 파일별 해시. 설치 명령이 갱신할 때 쓴다. 직접 고치지 않는다 |
| `docs/handbook/_config.json` | 설정 파일 |
| `docs/handbook/_restyle.json` | 이미 쓴 문서에 아직 적용하지 않은 작성 규칙. 키트를 갱신할 때 생기고, `/handbook restyle`이 비운다 |
| `docs/handbook/_style.md` | 핸드북 작성 규칙. BLUF와 STE 규칙, 한 사실 한 문서 규칙, 사실이 바뀔 때의 처리 기준이 있다 |
| `docs/handbook/_templates/` | 문서 템플릿 5개, 완성 예시 1개 |
| `docs/handbook/가이드/핸드북을-관리하는-방법.md` | 이 키트의 사용법을 핸드북 문서로 쓴 것. 프로젝트 사람들이 README 없이도 핸드북 관리 방법을 찾는다. 지우면 갱신할 때 다시 넣지 않는다 |
| `docs/inbox/`, `docs/archive/`, `docs/handbook/assets/` | 빈 폴더 |

## 7. 설정

`_config.json`을 직접 고치지 않아도 된다. `/handbook init`이 처음에 질문으로 설정한다. 설정을 바꾸려면 `/handbook setup`을 실행한다.

직접 고치려면 `docs/handbook/_config.json`을 연다. 키는 아래와 같다.

| 키 | 뜻 | 예 |
|---|---|---|
| `configured` | 설정 완료 여부. `false`면 `init`이 설정 질문부터 한다 | `true` |
| `project` | 프로젝트 설명 한 줄 | |
| `audience` | 핸드북 독자 | `"새로 합류한 백엔드 개발자"` |
| `init_sources` | `init`이 읽을 원본 메모 위치 | `["docs/notes/**/*.md"]` |
| `inbox` | inbox 위치 | `["docs/inbox/**/*.md"]` |
| `exclude` | `init_sources`와 `inbox`에서 뺄 경로 | `["docs/handbook/**"]` |
| `archive` | 아카이브 위치. 프로젝트 밖이어도 된다 | `"../myproj-archive"` |
| `archive_link_base` | 아카이브의 웹 주소. 있으면 각주가 링크가 된다 | `"https://git.company.com/..."` |
| `commit_mode` | 문서 커밋 방식: `ask` (묻는다), `always` (묻지 않고 커밋), `never` (커밋하지 않음) | `"ask"` |
| `commit_prefix` | 문서 커밋 메시지의 접두어. 빈 문자열이면 접두어를 붙이지 않는다 | `"docs(handbook)"` |
| `batch_chars` | 분류 에이전트 하나가 읽을 메모의 글자 수 상한 | `60000` |
| `parallel` | 동시에 실행할 에이전트 수 | `4` |

### 7.1 별도 저장소를 아카이브로 쓰기

1. 아카이브 저장소를 프로젝트 옆 폴더에 clone한다.
   ```bash
   git clone <아카이브 저장소 주소> ../myproj-archive
   ```
2. 설정 질문에서 아카이브 위치로 `../myproj-archive`를 입력한다.
3. 웹 주소가 있으면 `archive_link_base`에 입력한다. 웹 주소가 없으면 각주는 링크 없는 글자로 남는다.
4. 커밋 질문에서 "커밋"을 고르면 두 저장소에 각각 커밋된다. push는 두 저장소에서 각각 한다.

## 8. Claude 에이전트가 핸드북을 읽는 순서

설치 후 `CLAUDE.md`에 규칙이 들어간다. Claude 에이전트는 이 규칙에 따라 아래 순서로 찾는다. 답이 나오면 바로 멈춘다.

1. `docs/handbook/_toc.md`를 읽고 문서 1 ~ 2개를 고른다.
2. 고른 문서의 앞 20줄(정의 문단과 정보 표)을 읽는다.
3. 절 제목을 검색하고, 필요한 절만 읽는다.
4. 답이 절차나 목록이면 검색 결과 줄만으로 답하지 않고 그 절을 끝까지 읽는다.
5. 핸드북에 없으면 inbox를 검색한다.

Claude 에이전트는 출처(문서 경로와 절 제목)를 같이 말한다. `문서 간 불일치` 알림이 붙은 사실에 의존해야 하면, 진행하기 전에 사용자에게 묻는다.

에이전트가 문서를 잘 고르려면 각 문서의 frontmatter `summary`가 문서 내용과 맞아야 한다. `tags`에는 검색할 만한 다른 이름과 코드 이름을 넣는다.

> **참고: 중요한 작업에서는 "핸드북을 확인하고 진행해"라고 입력하십시오.** Claude 에이전트는 관련이 있다고 판단할 때만 핸드북을 읽습니다.

## 9. 조정

| 할 일 | 고칠 파일 |
|---|---|
| 사용량 줄이기 | `.claude/agents/*.md`의 `model:` 값. 작성 에이전트(`handbook-writer`)는 바꾸지 않는다 |
| 병렬 수 바꾸기 | `_config.json`의 `parallel` |
| 분류 묶음 크기 바꾸기 | `_config.json`의 `batch_chars` |
| 문체 바꾸기 | `_style.md`, `_templates/` |
| 핸드북 분류 바꾸기 | `_style.md` 3장, `handbook/SKILL.md`의 plan |
| 에이전트가 읽는 순서 바꾸기 | 프로젝트 `CLAUDE.md`의 '찾는 순서' |

키트 저장소를 고쳤으면 회귀 테스트를 실행한다. 테스트는 임시 폴더에 키트를 설치하고 스크립트를 실행한다.
```bash
cd ~/tools/wiki-kit && python3 -m unittest discover tests
```

## 10. 주의 사항

> **경고: 핸드북 변경 내용을 반드시 검토하십시오.** 핸드북은 기준 문서입니다. Claude가 잘못 쓴 내용을 승인하면, 그 내용이 기준이 됩니다.

> **경고: 비밀정보가 있는 메모는 설정에서 제외하십시오.** Claude Code는 원본 메모를 모델에 보냅니다. 회사의 AI 사용 정책을 따르십시오.

> **주의: 핸드북을 고친 뒤 `lint.py`를 실행하십시오.** 목차가 최신이 아니면 ERROR가 납니다. 에이전트는 목차로 문서를 고르므로, 오래된 목차는 잘못된 문서로 안내합니다.

- **문서 크기.** 400줄이 넘는 문서는 에이전트가 통째로 읽는 경우가 있다. lint가 40KB가 넘는 문서를 경고하면 `_style.md` 3.2의 기준으로 나눈다. `/handbook update`가 그런 문서에 메모를 반영할 때는 나눌 절을 제안한다.
- **코드보다 늦은 문서.** `lint.py`가 근거 코드가 바뀐 문서를 알려도 문서를 자동으로 고치지는 않는다. 바뀐 파일이 문서의 내용과 관계없을 수 있다. 대조하는 순서는 `_style.md` 8장에 있다.
- **이미지.** Claude는 원본 메모의 이미지를 `docs/handbook/assets/`에 복사한다. 아카이브에도 복사한다. 원래 이미지 파일은 지우지 않는다. 사람이 문서에 붙여넣은 이미지는 `toc.py`가 `assets/<문서 이름>/`으로 옮긴다.
- **스크린샷.** Claude는 스크린샷을 만들지 않는다. 대신 `TODO(사람)` 표시를 남긴다. 사용자가 이 표시를 보고 스크린샷을 넣는다.
- **Mermaid.** GitHub, GitLab, Obsidian, VS Code는 Mermaid를 그림으로 보여준다. 다른 뷰어에서는 `mmdc`로 SVG 파일을 만든다.
- **CI.** `lint.py`와 `toc.py --check`는 Claude 없이 실행된다. CI에 넣을 수 있다.

## 11. 출처

이 키트는 Anthropic의 [knowledge-wiki quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/managed-agents/knowledge-wiki)에서 방법을 가져왔다. 가져온 방법은 세 가지다: 사실마다 출처 붙이기, 충돌 보존하기, 목차를 먼저 읽고 필요한 부분만 읽기.
