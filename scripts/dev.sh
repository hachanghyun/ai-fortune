#!/usr/bin/env bash
# 내 컴퓨터에서 실행 : bash scripts/dev.sh  →  http://localhost:8787
# 종료 : Ctrl + C  (안 꺼지면 Git Bash 창을 닫으세요)
source "$(dirname "$0")/common.sh"
need_devvars
ensure_workerd || exit 1
PORT="${1:-8787}"
echo "브라우저에서 http://localhost:$PORT 를 여세요. (첫 실행은 파이썬 실행 환경을 내려받느라 1~2분 걸릴 수 있습니다)"
wr dev --port "$PORT"
