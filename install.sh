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
  [ "$rel" = "CLAUDE.handbook.md" ] && continue
  if [ -e "$DEST/$rel" ]; then
    echo "  건너뜀 (이미 있음): $rel"; skipped=$((skipped+1))
  else
    mkdir -p "$(dirname "$DEST/$rel")"; cp "$f" "$DEST/$rel"; copied=$((copied+1))
  fi
done < <(find "$SRC" -type f -print0)

if [ -f "$DEST/CLAUDE.md" ] && grep -qx "## 프로젝트 문서\(와 위키\)\?" "$DEST/CLAUDE.md"; then
  echo "  CLAUDE.md: 안내문이 이미 있어 건너뜀 (예전 안내문이면 template/CLAUDE.handbook.md로 바꾸세요)"
else
  { [ -f "$DEST/CLAUDE.md" ] && echo; cat "$SRC/CLAUDE.handbook.md"; } >> "$DEST/CLAUDE.md"
  echo "  CLAUDE.md: 핸드북 안내문 추가"
fi
echo "완료: $copied개 복사, $skipped개 건너뜀"
echo "다음: 이 프로젝트에서 Claude Code를 새로 열고 /handbook init"
echo "      (정리할 원본 폴더, 아카이브 위치 등은 init이 물어봅니다)"
