# [macOS] 다른 스크립트들이 공통으로 불러 쓰는 설정 (직접 실행하지 않습니다)
#   macOS 기본 bash(3.2)에서도 동작하도록 작성했습니다.
cd "$(dirname "${BASH_SOURCE[0]}")/../.." || exit 1

# Node.js 설치 위치 : 공식 설치 파일(/usr/local/bin), Homebrew(애플 실리콘 /opt/homebrew/bin)
for p in "/usr/local/bin" "/opt/homebrew/bin"; do
  [ -d "$p" ] && case ":$PATH:" in *":$p:"*) ;; *) PATH="$p:$PATH" ;; esac
done
export PATH

# wrangler(Cloudflare 도구)를 node로 직접 실행 (파이썬 · uv · pywrangler 필요 없음)
WRANGLER_JS="node_modules/wrangler/bin/wrangler.js"
wr() {
  if [ ! -f "$WRANGLER_JS" ]; then
    echo "✘ Cloudflare 도구가 설치되지 않았습니다. 먼저 bash scripts/mac/setup.sh 를 실행하세요."; exit 1
  fi
  node "$WRANGLER_JS" "$@"
}
need_devvars() {
  [ -f .dev.vars ] || { echo "✘ .dev.vars 가 없습니다. 먼저 bash scripts/mac/setup.sh 를 실행하세요."; exit 1; }
}

# 로컬 실행 엔진(workerd) 동작 확인 : 버전이 나오면 정상
workerd_ok() {
  local bin
  for bin in node_modules/@cloudflare/workerd-darwin-*/bin/workerd; do
    [ -f "$bin" ] && { "$bin" --version 2>/dev/null | grep -q "workerd"; return; }
  done
  return 1
}
ensure_workerd() {
  workerd_ok && return 0
  echo "  로컬 실행 엔진(workerd)이 실행되지 않습니다."
  echo "    · macOS 13.5(Ventura) 이상이 필요합니다. 지금 버전 : $(sw_vers -productVersion 2>/dev/null)"
  echo "      → 시스템 설정 → 일반 → 소프트웨어 업데이트"
  echo "    · 버전이 맞는데도 안 되면 : rm -rf node_modules 후 bash scripts/mac/setup.sh 다시 실행"
  return 1
}
