#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# [macOS] 인터넷에 배포 (한 번에) : bash scripts/mac/deploy.sh
#   ① Cloudflare 로그인 확인 (안 되어 있으면 브라우저 로그인)
#   ② 프론트엔드(public) + 백엔드(src/entry.py)를 Cloudflare Workers에 올리기
#   ③ .dev.vars 의 OpenAI 키를 배포 서버에 등록 (scripts/mac/secrets.sh)
#   코드를 고친 뒤 다시 올릴 때도 이 명령 하나면 됩니다.
# ─────────────────────────────────────────────────────────────
source "$(dirname "$0")/common.sh"
step() { printf "\n\033[1m%s\033[0m\n" "$1"; }

need_devvars

step "① Cloudflare 로그인 확인"
if wr whoami 2>&1 | grep -qi "not authenticated"; then
  echo "  브라우저가 열리면 Allow 를 누르세요."
  wr login || { echo "✘ 로그인 실패. 다시 실행해 보세요."; exit 1; }
fi
echo "  ✔ 로그인되어 있습니다"

step "② 배포 (프론트엔드 + 백엔드)"
echo "  처음 배포할 때 workers.dev 주소 이름을 물어보면 원하는 영문 이름을 입력하세요."
wr deploy || { echo "✘ 배포 실패. 위 오류 메시지를 확인하세요. 오류 내용을 Claude Code에 붙여 넣고 물어보세요."; exit 1; }

step "③ 키 등록"
bash scripts/mac/secrets.sh || exit 1

printf "\n\033[1m배포 완료!\033[0m\n"
echo "  위에 출력된 https://ai-fortune.○○○.workers.dev 주소를 휴대폰에서 열고, 화면의 QR 버튼으로 다른 사람에게 공유해 보세요."
