#!/bin/bash
# sync-events の保存。約1時間の取り込み中に main が進んでいても、取り込んだ分を捨てない（2026-12-26）
# 1本のまとまりごとに見て、main で変わっていなければ取り込んだ分を入れ、変わっていれば main の方を残す（次の取り込みで反映される）
set -u
SPOTS="spots COVERAGE.md tools/popular_links.json tools/official_spots.json tools/official_geocache.json"
ONES="events.json home_events.json business.json tools/pref_events_cache.json tools/school_events_cache.json"
BASE=$(git rev-parse HEAD)
git add $ONES $SPOTS || exit 1
git diff --cached --quiet && { echo "変わったものなし"; exit 0; }
MSG="daily sync $(date -u +%F)"
git commit -qm "$MSG" || exit 1
OURS=$(git rev-parse HEAD)
for i in 1 2 3 4 5; do
  git push origin HEAD:main && exit 0
  git fetch -q origin main || { sleep 5; continue; }
  git reset -q --hard FETCH_HEAD || exit 1
  if git diff --quiet "$BASE" FETCH_HEAD -- $SPOTS; then
    git rm -rq --cached $SPOTS && rm -rf $SPOTS && git checkout "$OURS" -- $SPOTS || exit 1
  else
    echo "::warning::取り込み中にスポットのデータが直されたので、スポットは main の方を残した（次の取り込みで反映）"
  fi
  for f in $ONES; do
    if git diff --quiet "$BASE" FETCH_HEAD -- "$f"; then
      git checkout "$OURS" -- "$f" || exit 1
    else
      echo "::warning::取り込み中に $f が直されたので、main の方を残した（次の取り込みで反映）"
    fi
  done
  git diff --cached --quiet && { echo "入れるものが残らなかった"; exit 0; }
  git commit -qm "$MSG" || exit 1
done
echo "::error::5回試しても保存できなかった"; exit 1
