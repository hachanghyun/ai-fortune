#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# 처음 한 번 실행하는 설치 스크립트 (Windows Git Bash 기준, macOS 터미널도 동작)
#   사용법 : 프로젝트 폴더에서  bash scripts/setup.sh
#   하는 일 : ① Node.js 위치(PATH) 등록  ② 설치 확인
#            ③ Cloudflare 도구(wrangler) 설치 · 실행 엔진 확인  ④ site 폴더 검사  ⑤ .dev.vars 만들기
#   필요한 프로그램은 Git과 Node.js 두 개뿐입니다. (파이썬 설치 필요 없음)
#   여러 번 실행해도 안전합니다.
# ─────────────────────────────────────────────────────────────
set -u
source "$(dirname "$0")/common.sh"

ok()   { printf "  \033[32m✔\033[0m %s\n" "$1"; }
bad()  { printf "  \033[31m✘\033[0m %s\n" "$1"; }
step() { printf "\n\033[1m%s\033[0m\n" "$1"; }

# ① PATH 등록 : 다음에 Git Bash를 열 때도 node를 찾을 수 있게 ~/.bashrc 에 적어 둔다
step "① Node.js 위치(PATH) 등록"
BASHRC="$HOME/.bashrc"
MARK="# >>> ai-class path >>>"
if ! grep -qF "$MARK" "$BASHRC" 2>/dev/null; then
  cat >> "$BASHRC" <<'RC'
# >>> ai-class path >>>
for p in "/c/Program Files/nodejs" "$APPDATA/npm"; do
  [ -d "$p" ] && case ":$PATH:" in *":$p:"*) ;; *) PATH="$p:$PATH" ;; esac
done
export PATH
# <<< ai-class path <<<
RC
  ok "~/.bashrc 에 등록했습니다"
else
  ok "이미 등록되어 있습니다"
fi

# ② 설치 확인
step "② 설치 확인"
missing=0
check() {
  if command -v "$1" >/dev/null 2>&1; then
    ok "$1 $("$1" --version 2>&1 | head -1)"
  else
    bad "$1 없음 → $2"; missing=1
  fi
}
check git  "https://git-scm.com/downloads 에서 설치"
check node "https://nodejs.org 에서 LTS 설치 후 Git Bash를 닫았다가 다시 열기"
check npm  "Node.js를 설치하면 함께 설치됩니다. Git Bash를 닫았다가 다시 열기"
if [ "$missing" = 1 ]; then
  printf "\n설치되지 않은 프로그램이 있습니다. 설치 후 Git Bash를 새로 열고 다시 실행하세요.\n"
  exit 1
fi

# ③ Cloudflare 도구 설치 (node_modules 폴더에 설치됨)
step "③ Cloudflare 도구(wrangler) 설치 · 실행 엔진 확인 (1~3분)"
npm install --no-fund --no-audit || { bad "npm install 실패. 인터넷 연결을 확인하고 다시 실행하세요"; exit 1; }
if wr --version >/dev/null 2>&1; then
  ok "wrangler $(wr --version 2>/dev/null | tail -1)"
else
  bad "wrangler 실행 확인 실패 → node node_modules/wrangler/bin/wrangler.js --version 을 직접 실행해 오류를 확인하세요"; exit 1
fi
if ensure_workerd; then
  ok "로컬 실행 엔진(workerd) 정상"
else
  bad "로컬 실행 엔진(workerd) 준비 실패"
  exit 1
fi

# ④ site 폴더 검사 (사이트 설정 · 점술사 말투)
step "④ site 폴더 검사"
node scripts/build-site.js || { bad "site 폴더 파일을 고친 뒤 다시 실행하세요"; exit 1; }

# ⑤ 비밀값 파일
step "⑤ .dev.vars (비밀값 파일)"
if [ ! -f .dev.vars ]; then
  cp .dev.vars.example .dev.vars
  ok ".dev.vars 를 만들었습니다 → 편집기로 열어 키를 채우세요 (README 4-1)"
else
  ok ".dev.vars 가 이미 있습니다"
fi

printf "\n\033[1m설치 완료!\033[0m\n"
echo "  1) VS Code에서 .dev.vars 를 열어 OpenAI 키를 넣고 저장"
echo "  2) 실행 : bash scripts/dev.sh"
