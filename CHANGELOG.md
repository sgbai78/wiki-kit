# 키트 변경 내역

키트를 갱신하면 `install.py`가 프로젝트에 설치된 버전 이후의 항목을 보여준다. "기존 문서 갱신" 항목이 있으면 그 명령으로 이미 쓴 핸드북 문서에도 새 규칙을 적용한다.

## v4 (2026-12-11)

- `install.py`가 이미 쓴 문서에 다시 적용할 규칙을 `docs/handbook/_restyle.json`에 적는다. `/handbook restyle`을 규칙 번호 없이 실행하면 이 규칙을 모두 적용한다.
- `lint.py`가 설치된 키트 버전과 아직 적용하지 않은 규칙을 보여준다.

## v3 (2026-12-11)

- `_style.md` 1.8: 독자의 판단이나 행동을 바꾸지 않는 문장을 쓰지 않는다. 없는 것, 없앤 것, 고르지 않은 방법, 문서 자체에 대한 문장이 해당한다.
- `_style.md` 1.6: 미확인 표시는 독자가 의존하는 사실에만 쓴다.
- `_style.md` 6장: 이미 있는 문서를 고칠 때 각주 번호를 바꾸지 않는다. 번호 정리는 `footnotes.py`로 따로 한다.
- `lint.py`: 정의가 없거나 쓰이지 않거나 중복된 각주를 ERROR로 잡는다.
- `install.py`: 이미 설치된 프로젝트에서 다시 실행하면 키트 파일을 갱신한다. 프로젝트에서 고친 파일은 `.kit-new`로 알린다.
- `/handbook restyle <규칙 번호>`: 이미 쓴 문서에 규칙 하나를 적용한다.

### 기존 문서 갱신

- `/handbook restyle 1.8`
- `/handbook restyle 1.6`

## v2 (2026-12-11)

- 에이전트용 위키(`docs/wiki/`)를 만들지 않는다. 에이전트는 핸드북과 자동 목차(`_toc.md`)를 읽는다.
- 설정 파일이 `docs/wiki/config.json`에서 `docs/handbook/_config.json`으로, 스크립트가 `scripts/wiki/`에서 `scripts/handbook/`으로 옮겨졌다.
- `_style.md` 1.7: 한 사실은 한 문서에만 쓴다. 8장: `## 역사` 절 대신 바뀐 사실의 처리 기준을 따른다.

### 기존 문서 갱신

- v1에서 올라오면 `docs/wiki/`, `scripts/wiki/`, `.claude/skills/wiki/`, 위키 에이전트 4개(`wiki-extractor`, `wiki-verifier`, `wiki-organizer`, `handbook-historian`)를 지운다. `CLAUDE.md`의 "## 프로젝트 문서와 위키" 절은 `CLAUDE.md.kit-new`의 내용으로 바꾼다.
- `## 역사` 절이 있는 문서는 `_style.md` 8장에 따라 정리한다. `lint.py`가 이 절을 WARN으로 알려준다.

## v1 (2026-12-08)

- 처음 버전. 원본 메모로 핸드북을 쓰고, 핸드북으로 에이전트용 위키를 만든다.
