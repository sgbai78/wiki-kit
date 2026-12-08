#!/usr/bin/env bash
# 사용법: ./install.sh <프로젝트 경로>
# 기존 파일은 덮어쓰지 않는다. CLAUDE.md 에는 안내문을 덧붙인다 (이미 있으면 건너뜀).
set -euo pipefail
SRC="$(cd "$(dirname "$0")/template" && pwd)"
DEST="${1:?프로젝트 경로를 주세요: ./install.sh ../my-project}"
DEST="$(cd "$DEST" && pwd)"

copied=0; skipped=0
while IFS= read -r -d '' f; do
  rel="${f#"$SRC"/}"
  [ "$rel" = "CLAUDE.wiki.md" ] && continue
  if [ -e "$DEST/$rel" ]; then
    echo "  건너뜀 (이미 있음): $rel"; skipped=$((skipped+1))
  else
    mkdir -p "$(dirname "$DEST/$rel")"; cp "$f" "$DEST/$rel"; copied=$((copied+1))
  fi
done < <(find "$SRC" -type f -print0)

if [ -f "$DEST/CLAUDE.md" ] && grep -q "## 프로젝트 문서와 위키" "$DEST/CLAUDE.md"; then
  echo "  CLAUDE.md: 안내문이 이미 있어 건너뜀"
else
  { [ -f "$DEST/CLAUDE.md" ] && echo; cat "$SRC/CLAUDE.wiki.md"; } >> "$DEST/CLAUDE.md"
  echo "  CLAUDE.md: 위키 안내문 추가"
fi
echo "완료: $copied개 복사, $skipped개 건너뜀"
echo "다음: $DEST/docs/wiki/config.json 의 project, audience, init_sources, archive 를 고친 뒤"
echo "      Claude Code를 새로 열고 /handbook init"
