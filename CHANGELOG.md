# 키트 변경 내역

키트를 갱신하면 `install.py`가 프로젝트에 설치된 버전 이후의 항목을 보여준다. "기존 문서 갱신" 항목이 있으면 그 명령으로 이미 쓴 핸드북 문서에도 새 규칙을 적용한다.

## v10 (2026-12-12)

- 대체 텍스트가 비었거나 `alt text`, `image`처럼 에디터가 넣은 기본 문구면 `toc.py`가 이미지 이름을 바꾸지 않는다. `lint.py`가 WARN으로 알리고, `/handbook update`가 이미지를 보고 대체 텍스트를 쓴다. 그다음 `toc.py`가 자동으로 붙은 파일 이름을 바꾼다.
- 설치 명령이 키트 저장소의 경로를 사용자 홈의 `.wiki-kit.json`에 적는다. 그 저장소에 설치된 버전보다 새 버전이 있으면 `lint.py`와 `/handbook update`가 설치 명령을 알려 준다.
- `/handbook update`에서 반영 계획을 진행하지 않으면 아카이브 계획(`_archive-plan.json`)을 지우고 직접 고친 문서의 마무리만 한다.
- 가이드 템플릿의 `## 잘 안 될 때` 절 제목을 `## 자주 나는 오류`로 바꿨다.

### 기존 문서 갱신

- 이미 쓴 가이드 문서의 `## 잘 안 될 때`는 그대로 둬도 된다. 바꾸려면 제목을 `## 자주 나는 오류`로 고치고 `/handbook update`를 실행한다.

## v9 (2026-12-12)

- `/handbook absorb`를 `/handbook update`로 바꾸고, 사람이 직접 고친 문서의 마무리를 같은 명령에 합쳤다. `absorb`도 같은 절차를 실행한다.
- inbox에 메모가 없으면 `update`가 에이전트를 부르지 않는다. 목차와 이미지 정리, frontmatter 오류, 고아 문서, `updated` 날짜는 스크립트와 편집장이 직접 고친다.
- 메모를 반영해도 새 문서가 없으면 `handbook-editor`를 부르지 않는다. 대문의 최근 변경은 편집장이 직접 쓴다.
- `/handbook lint`는 검사 결과만 보여주고 파일을 고치지 않는다. 고치는 일은 `update`가 한다.

### 기존 문서 갱신

- 대문(`docs/handbook/README.md`) 맨 아래 안내문의 `/handbook absorb`를 `/handbook update`로 바꾼다.

## v8 (2026-12-12)

- 설치할 때 핸드북 사용법 문서(`docs/handbook/가이드/핸드북을-관리하는-방법.md`)를 넣는다. 사용자가 이 문서를 지우면 갱신할 때 다시 넣지 않는다.
- `/handbook init`과 `lint.py`가 키트가 넣은 문서를 기존 핸드북 문서로 세지 않는다.
- `commit_prefix`가 빈 문자열이면 문서 커밋 메시지에 접두어를 붙이지 않는다. 커밋 메시지 머리말을 지우는 훅을 쓰는 프로젝트에 쓴다.
- `install.py`가 `template/` 안의 `__pycache__`를 복사하지 않는다. 템플릿에서 스크립트를 실행한 뒤 설치가 `UnicodeDecodeError`로 멈추던 문제를 고쳤다.
- 설치 명령과 스크립트가 Windows에서도 파일을 LF로 쓴다.

### 기존 문서 갱신

- 이미 핸드북이 있으면 사용법 문서가 고아 문서로 나온다. `docs/handbook/가이드/README.md`에 링크를 한 줄 더하고 `python3 scripts/handbook/toc.py`를 실행한다.

## v7 (2026-12-12)

- `toc.py`가 목차를 쓴 뒤 이미지를 정리한다. 문서가 쓰는 이미지를 `assets/<문서 이름>/`으로 옮기고 링크를 고친다. `image.png`처럼 자동으로 붙은 파일 이름은 대체 텍스트로 바꾼다. 어느 문서도 쓰지 않는 이미지는 지울지 묻는다.
- `assets.py`를 추가했다. `toc.py`와 같은 정리를 따로 실행하고, `--apply --delete-unused`로 쓰지 않는 이미지를 지운다.
- `lint.py`가 YAML로 읽히지 않는 frontmatter 값(`: `, ` #`, 기호로 시작하는 값)을 ERROR로 잡는다. HTML `<img>`의 대상 파일도 검사하고, 자리가 틀리거나 쓰이지 않는 이미지를 WARN으로 알린다.
- `_style.md` 3장: frontmatter 값에 쓰면 안 되는 문자를 정했다. 4.2: 붙여넣은 이미지의 정리 방식을 적었다.
- `toc.py`가 큰따옴표나 작은따옴표로 감싼 frontmatter 값에서 따옴표를 빼고 목차에 쓴다.

### 기존 문서 갱신

- 터미널에서 `python3 scripts/handbook/lint.py`를 실행한다. frontmatter ERROR가 나온 문서는 값에서 문제 문자를 뺀다.
- `python3 scripts/handbook/toc.py`를 실행해 이미 넣은 이미지를 정리한다.

## v6 (2026-12-11)

- `_style.md` 1.8을 "사실에 첨언을 붙이지 않는다"로 바꿨다. 지운 내용을 언급하는 말은 첨언의 한 예다. 동작을 설명하는 부정문은 첨언이 아니므로 남긴다.
- restyle 모드: 점검 문구에 걸린 줄만 보고, 규칙에 분명히 어긋날 때만 고친다. 기본은 남기는 것이다.

## v5 (2026-12-11)

- `_style.md` 1.8: 남기는 문장의 예외를 늘렸다. 찾아볼 만한 코드가 없다는 사실, 참여하지 않는 구성요소, 설계상 하지 않는 동작, 다른 문서의 옛 설명(8장), 결정기록의 계획과 선택지가 해당한다. 점검 문구를 어간으로 바꿔 "~습니다"체 문장도 찾는다.
- restyle 모드: 판단이 서지 않는 문장은 남긴다. 고치거나 지운 문장마다 근거를 보고하고, 검토 단계에서 표로 보여준다.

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
