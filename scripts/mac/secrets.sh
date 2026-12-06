#!/usr/bin/env bash
# [macOS] 배포 서버에 비밀값 등록 : bash scripts/mac/secrets.sh
#   .dev.vars 에 적힌 값을 읽어서 Cloudflare에 등록합니다. (화면에 값이 보이지 않음)
#   OPENAI_API_KEY 를 등록합니다.
source "$(dirname "$0")/common.sh"
need_devvars

value_of() {  # .dev.vars 에서 값 꺼내기 (윈도우 줄바꿈 · 따옴표 제거)
  grep -E "^$1=" .dev.vars | tail -1 | cut -d= -f2- | tr -d '\r' | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//"
}

put() {
  if printf '%s' "$2" | wr secret put "$1" >/dev/null 2>&1; then
    echo "✔ $1 등록"
  else
    echo "✘ $1 등록 실패 → bash scripts/mac/deploy.sh 로 배포부터 하세요"; exit 1
  fi
}

key=$(value_of OPENAI_API_KEY)
if [ -z "$key" ] || [[ "$key" == *여기에* ]]; then echo "✘ .dev.vars 의 OPENAI_API_KEY 가 비어 있습니다"; exit 1; fi
put OPENAI_API_KEY "$key"

echo "완료! 배포 주소를 새로고침하세요."
