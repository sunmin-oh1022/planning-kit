#!/usr/bin/env bash
# 빌드 담당 세션 등록·해제·확인 (rules/methodology/parallel-sessions.md)
#   bash scripts/build-owner.sh claim            — 이 세션을 빌드 담당으로 등록
#   bash scripts/build-owner.sh release          — 담당 해제(담당 세션만)
#   bash scripts/build-owner.sh release --force  — 다른 세션 등록도 해제(사용자 확인 뒤에만)
#   bash scripts/build-owner.sh status           — 담당 세션과 대기열 건수
# 담당이 등록돼 있으면 다른 세션의 빌드·검사 실행은 .claude/hooks/build-guard.py 가 막는다.
# 담당 세션 프로세스가 끝나면 등록은 저절로 풀린 것으로 본다.
set -euo pipefail
cd "$(dirname "$0")/.."
OWNER=.claude/build-owner
me="${CLAUDE_CODE_SESSION_ID:-}"
mypid="${CLAUDE_PID:-}"

# 대기열 위치는 훅과 같은 설정(.claude/build-guard.json 의 queue)에서 읽는다
QUEUE=$(python3 - <<'PY' 2>/dev/null || true
import json
try:
    print(json.load(open('.claude/build-guard.json', encoding='utf-8')).get('queue') or '')
except Exception:
    print('')
PY
)
QUEUE="${QUEUE:-prototype/BUILD-QUEUE.md}"

alive() { [ -n "${1:-}" ] && kill -0 "$1" 2>/dev/null; }
field() { if [ -f "$OWNER" ]; then sed -n "s/^$1=//p" "$OWNER"; fi; }

case "${1:-status}" in
  claim)
    if [ -z "$me" ] || [ -z "$mypid" ]; then
      echo "세션 정보를 알 수 없어 등록하지 못했습니다(Claude Code 세션 안에서 실행)."; exit 1
    fi
    cur=$(field session); pid=$(field pid)
    if [ -n "$cur" ] && [ "$cur" != "$me" ] && alive "$pid"; then
      echo "이미 다른 세션이 빌드 담당입니다: $(field host) (등록 $(field claimed_at)). 바꾸려면 사용자 확인 뒤 release --force 하세요."; exit 1
    fi
    mkdir -p .claude
    {
      echo "session=$me"
      echo "host=${CLAUDE_CODE_HOST_SESSION_ID:-$me}"
      echo "pid=$mypid"
      echo "claimed_at=$(date '+%Y-%m-%d %H:%M')"
    } > "$OWNER"
    echo "빌드 담당 등록: ${CLAUDE_CODE_HOST_SESSION_ID:-$me}"
    ;;
  release)
    cur=$(field session)
    [ -n "$cur" ] || { echo "등록된 빌드 담당이 없습니다."; exit 0; }
    if [ "$cur" != "$me" ] && [ "${2:-}" != "--force" ] && alive "$(field pid)"; then
      echo "다른 세션의 등록입니다: $(field host). 사용자 확인 뒤 release --force 하세요."; exit 1
    fi
    rm -f "$OWNER"; echo "빌드 담당 해제"
    ;;
  status)
    if [ -n "$(field session)" ] && alive "$(field pid)"; then
      mark=""; [ "$(field session)" = "$me" ] && mark=" (이 세션)"
      echo "빌드 담당: $(field host)$mark, 등록 $(field claimed_at)"
    else
      echo "빌드 담당: 없음 — 어느 세션이든 빌드할 수 있습니다."
    fi
    n=0; [ -f "$QUEUE" ] && n=$(grep -c '^## ' "$QUEUE" || true)
    echo "빌드 대기열($QUEUE): ${n}건"
    ;;
  *) echo "사용법: bash scripts/build-owner.sh claim|release [--force]|status"; exit 2 ;;
esac
