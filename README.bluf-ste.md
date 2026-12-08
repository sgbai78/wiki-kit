# 프로젝트 핸드북 키트

> **요약**
> - 이 키트는 정리되지 않은 md 메모를 핸드북으로 바꾼다.
> - 핸드북은 사람이 읽는 백과사전형 문서다. 핸드북이 프로젝트의 기준 문서가 된다.
> - 설치 후 Claude Code에서 `/handbook init`을 한 번 실행한다.
> - 이후에는 핸드북을 고치고 `/wiki update`를 실행한다.
> - **경고: 핸드북 변경 내용을 반드시 검토하십시오.** 검토하지 않으면 잘못된 내용이 기준 문서에 들어갑니다.

*이 문서는 BLUF 구조와 ASD-STE100 문장 규칙으로 쓴 비교용 버전이다. 내용은 [README.md](README.md)와 같다.*

## 1. 용어

이 문서는 아래 용어만 쓴다. 같은 대상에 다른 이름을 쓰지 않는다.

| 용어 | 뜻 | 위치 |
|---|---|---|
| 원본 메모 | 정리되지 않은 기존 md 파일 | 프로젝트 안의 여러 폴더 |
| 핸드북 | 사람이 읽는 기준 문서 | `docs/handbook/` |
| 에이전트 위키 | Claude가 읽는 요약 문서. 핸드북에서 만든다 | `docs/wiki/` |
| inbox | 핸드북에 아직 넣지 않은 새 메모 | `docs/inbox/` |
| 아카이브 | 핸드북에 넣은 뒤 옮긴 원본 메모 | `docs/archive/` 또는 별도 저장소 |
| 터미널 | 셸 명령을 입력하는 창 | |
| 채팅창 | Claude Code에서 `/` 명령을 입력하는 창 | |

## 2. 처음 시작하기

### 2.1 필요한 것

- Claude Code (CLI, 데스크톱 앱, IDE 확장 중 하나)
- Python 3
- git

### 2.2 절차

1. 터미널에서 키트를 받는다. PC마다 한 번만 한다.
   `git clone https://github.com/sgbai78/wiki-kit.git ~/tools/wiki-kit`
2. 터미널에서 프로젝트에 키트를 설치한다.
   `~/tools/wiki-kit/install.sh ~/work/my-project`
3. 프로젝트 폴더에서 Claude Code를 새로 연다.
   `cd ~/work/my-project && claude`
4. 채팅창에 `/handbook init`을 입력한다.
5. 질문에 답한다. 질문은 4개다: 원본 메모 폴더, 아카이브 위치, 핸드북 독자, 프로젝트 설명.
6. 핸드북 문서 계획을 확인한다. 계획 파일은 `docs/handbook/_plan.md`다.
7. 핸드북을 검토한다. `docs/handbook/README.md`부터 연다.
8. 결과가 맞으면 "승인"을 고른다. Claude가 원본 메모를 아카이브로 옮긴다. 그 다음 에이전트 위키를 만든다.
9. 터미널에서 커밋한다.
   `git add -A && git commit -m "핸드북 생성"`
10. 아카이브가 별도 저장소면 그 저장소에서도 커밋한다.

> **주의: 3단계에서 Claude Code를 새로 여십시오.** 설치 전에 연 세션은 `/handbook` 명령을 모릅니다.

> **주의: 처음에는 폴더 하나로 시험하십시오.** `init`은 원본 메모를 두 번 읽습니다. 그래서 사용량이 큽니다.

## 3. 평소에 쓰기

| 상황 | 위치 | 명령 |
|---|---|---|
| 핸드북을 고쳤다 | 채팅창 | `/wiki update` |
| inbox에 메모가 있다 | 채팅창 | `/handbook absorb` |
| 상태를 확인한다 | 채팅창 | `/handbook lint` |
| 상태를 확인한다 (Claude 없이) | 터미널 | `python3 scripts/wiki/lint.py` |
| 설정을 바꾼다 | 채팅창 | `/handbook setup` |
| 에이전트 위키를 다시 만든다 | 채팅창 | `/wiki build` |
| 키트의 새 버전을 받는다 | 터미널 | `cd ~/tools/wiki-kit && git pull` |

### 3.1 inbox 메모를 핸드북에 넣기

1. 채팅창에 `/handbook absorb`를 입력한다.
2. 반영 계획을 확인한다. 계획에는 고칠 문서, 새 문서, 넣지 않을 메모가 있다.
3. 변경 내용을 검토한다. 터미널에서 `git diff docs/handbook`를 실행한다.
4. 결과가 맞으면 "승인"을 고른다. Claude가 메모를 아카이브로 옮긴다. 그 다음 에이전트 위키를 고친다.
5. 결과가 틀리면 "되돌리기"를 고른다. Claude가 핸드북을 원래대로 되돌린다. 메모는 inbox에 남는다.

### 3.2 핸드북을 직접 고치기

1. 핸드북 문서를 연다.
2. 내용을 고친다.
3. 사실이 바뀌었으면 이전 내용을 `## 역사` 섹션으로 옮긴다. 날짜를 같이 쓴다.
4. 채팅창에 `/wiki update`를 입력한다.

> **참고:** 키트의 새 버전은 설치한 프로젝트에 자동으로 들어가지 않습니다. 바뀐 파일을 직접 복사하십시오.

## 4. 구조

```mermaid
flowchart LR
    O[원본 메모] -->|/handbook init| H[핸드북]
    I[inbox] -->|/handbook absorb| H
    O -.->|승인 후| A[(아카이브)]
    I -.->|승인 후| A
    P[사람] -->|직접 수정| H
    H -->|/wiki update| W[에이전트 위키]
    W -.->|참고| S[Claude 세션]
    S -.->|새 메모| I
```

| 위치 | 역할 | 수정하는 주체 |
|---|---|---|
| 핸드북 | 기준 문서. 다이어그램, 이미지, 각주 출처가 있다 | 사람, `/handbook absorb` |
| 에이전트 위키 | 짧은 사실 목록. 사실마다 핸드북 출처가 있다 | `/wiki update`만 |
| inbox | 새 메모 | 사람, Claude 세션 |
| 아카이브 | 원본 메모. 핸드북 각주가 이 파일을 가리킨다 | 스크립트만 |

Claude는 원본 메모의 내용을 고치지 않는다. 옮길 때 frontmatter만 붙인다. frontmatter 항목은 `date`, `archived`, `original_path`, `absorbed_into`다.

## 5. 설치되는 파일

`install.sh`는 아래 파일을 프로젝트에 복사한다. 이미 있는 파일은 덮어쓰지 않는다. `CLAUDE.md`에는 안내문을 덧붙인다.

| 파일 | 역할 |
|---|---|
| `.claude/skills/handbook/` | `/handbook` 명령: init, absorb, setup, plan, lint |
| `.claude/skills/wiki/` | `/wiki` 명령: update, build, status, lint |
| `.claude/agents/` | 서브에이전트 6개 |
| `scripts/wiki/manifest.py` | 바뀐 파일을 찾는다. 파일을 배치로 나눈다 |
| `scripts/wiki/archive.py` | 원본 메모를 아카이브로 옮긴다. 이미지도 복사한다 |
| `scripts/wiki/lint.py` | 깨진 링크, 빠진 출처, 고아 문서를 찾는다 |
| `scripts/wiki/setup.py` | md 파일 후보를 찾는다. 설정을 저장한다 |
| `docs/wiki/config.json` | 설정 파일 |
| `docs/wiki/_schema.md` | 에이전트 위키 규칙 |
| `docs/handbook/_style.md` | 핸드북 문체 규칙 |
| `docs/handbook/_templates/` | 문서 템플릿 5개, 완성 예시 1개 |
| `docs/inbox/`, `docs/archive/` | 빈 폴더 |

스크립트는 Python 3 표준 라이브러리만 쓴다. 스크립트는 Claude를 호출하지 않는다.

## 6. 설정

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

### 6.1 별도 저장소를 아카이브로 쓰기

1. 아카이브 저장소를 프로젝트 옆 폴더에 clone한다. 예: `../myproj-archive`
2. 설정 질문에서 아카이브 위치로 그 경로를 입력한다.
3. 웹 주소가 있으면 `archive_link_base`에 입력한다. 웹 주소가 없으면 각주는 링크 없는 글자로 남는다.
4. 원본 메모를 옮긴 뒤 두 저장소에서 각각 커밋한다.

## 7. Claude 세션이 에이전트 위키를 읽는 순서

설치 후 `CLAUDE.md`에 규칙이 들어간다. Claude 세션은 이 규칙에 따라 아래 순서로 찾는다.

1. `docs/wiki/_index.md`의 "어디서 시작할까"를 읽는다.
2. 필요한 파일의 `## 현재 상태`를 읽는다.
3. 에이전트 위키에 없으면 inbox를 검색한다.

Claude 세션은 출처를 같이 말한다. `CONFLICT` 표시가 있는 사실에 의존해야 하면, 진행하기 전에 사용자에게 묻는다.

> **참고: 중요한 작업에서는 "위키를 확인하고 진행해"라고 입력하십시오.** Claude 세션은 관련이 있다고 판단할 때만 에이전트 위키를 읽습니다.

## 8. 조정

| 목적 | 고칠 파일 |
|---|---|
| 사용량을 줄인다 | `.claude/agents/*.md`의 `model:` 값. 추출과 작성 에이전트는 바꾸지 않는다 |
| 병렬 수를 바꾼다 | `config.json`의 `parallel` |
| 배치 크기를 바꾼다 | `config.json`의 `batch_chars` |
| 문체를 바꾼다 | `_style.md`, `_templates/` |
| 핸드북 분류를 바꾼다 | `_style.md` 3장, `handbook/SKILL.md`의 plan |
| 에이전트 위키 분류를 바꾼다 | `_schema.md` 1장 |

## 9. 주의 사항

> **경고: 핸드북 변경 내용을 반드시 검토하십시오.** 핸드북은 기준 문서입니다. Claude가 잘못 쓴 내용을 승인하면, 그 내용이 기준이 됩니다.

> **경고: 비밀정보가 있는 메모는 설정에서 제외하십시오.** Claude Code는 원본 메모를 모델에 보냅니다. 회사의 AI 사용 정책을 따르십시오.

> **주의: `lint.py` 결과를 확인하십시오.** 추출 에이전트들은 같은 파일을 동시에 고칩니다. 그래서 내용이 빠질 수 있습니다.

- **이미지.** Claude는 원본 메모의 이미지를 `docs/handbook/assets/`에 복사한다. 아카이브에도 복사한다. 원래 이미지 파일은 지우지 않는다.
- **스크린샷.** Claude는 스크린샷을 만들지 않는다. 대신 `TODO(사람)` 표시를 남긴다.
- **Mermaid.** GitHub, GitLab, Obsidian, VS Code는 Mermaid를 그림으로 보여준다. 다른 뷰어에서는 `mmdc`로 SVG 파일을 만든다.
- **CI.** `lint.py`는 Claude 없이 실행된다. CI에 넣을 수 있다.

## 10. 출처

이 키트는 Anthropic의 [knowledge-wiki quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/managed-agents/knowledge-wiki)에서 방법을 가져왔다. 가져온 방법은 3가지다: 사실마다 출처 붙이기, 충돌 보존하기, 추출 → 검증 → 정리 순서. 이 키트는 별도 API 없이 Claude Code 안에서 실행된다.
