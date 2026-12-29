#!/usr/bin/env bash
# 사용법: bash scripts/publish.sh "커밋 메시지"
# 빌드 → 안전장치 검사 → 커밋 → 푸시(origin main) 를 한 번에 실행합니다.
set -euo pipefail
cd "$(dirname "$0")/.."

MSG="${1:-사이트 갱신}"
python3 scripts/build_site.py
git add -A
if git diff --cached --quiet; then
  echo "변경 사항이 없습니다."
  exit 0
fi
git commit -m "$MSG"
git push origin main
URL=$(python3 -c "import sys; sys.path.insert(0, 'scripts'); import build_site; print(build_site.SITE_URL)")
echo "✓ 푸시 완료 — 1분 안에 ${URL}/ 에 반영됩니다."
