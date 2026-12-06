# 다른 스크립트들이 공통으로 불러 쓰는 설정 (직접 실행하지 않습니다)
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
for p in "/c/Program Files/nodejs" "${APPDATA:-/nonexistent}/npm"; do
  [ -d "$p" ] && case ":$PATH:" in *":$p:"*) ;; *) PATH="$p:$PATH" ;; esac
done
export PATH

# wrangler(Cloudflare 도구)를 node로 직접 실행합니다.
#   uv · pywrangler · npx.ps1 같은 중간 실행 파일을 거치지 않아서
#   Windows 스마트 앱 컨트롤 · PowerShell 실행 정책에 막히지 않습니다.
WRANGLER_JS="node_modules/wrangler/bin/wrangler.js"
wr() {
  if [ ! -f "$WRANGLER_JS" ]; then
    echo "✘ Cloudflare 도구가 설치되지 않았습니다. 먼저 bash scripts/setup.sh 를 실행하세요."; exit 1
  fi
  node "$WRANGLER_JS" "$@"
}
need_devvars() {
  [ -f .dev.vars ] || { echo "✘ .dev.vars 가 없습니다. 먼저 bash scripts/setup.sh 를 실행하세요."; exit 1; }
}

# 로컬 실행 엔진(workerd) 동작 확인 : 버전이 나오면 정상
#   Windows에서 아무것도 안 나오면 Microsoft Visual C++ 런타임이 없는 것 (write EOF 오류의 원인)
workerd_ok() {
  local bin
  for bin in node_modules/@cloudflare/workerd-*/bin/workerd.exe node_modules/@cloudflare/workerd-*/bin/workerd; do
    [ -f "$bin" ] && { "$bin" --version 2>/dev/null | grep -q "workerd"; return; }
  done
  return 1
}
vcredist_help() {
  echo "  Microsoft Visual C++ 런타임을 직접 설치하세요. (README 1-1 ③)"
  echo "    https://aka.ms/vs/17/release/vc_redist.x64.exe 를 받아 실행 → 설치 → Git Bash 다시 열기"
}

# Visual C++ 런타임 자동 설치 (Windows 전용, Microsoft 공식 설치 파일)
#   "이 앱이 디바이스를 변경하도록 허용하시겠어요?" 창이 뜨면 [예]를 누르면 됩니다.
install_vcredist() {
  case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) ;; *) return 1 ;; esac
  local file="${TEMP:-/tmp}/vc_redist.x64.exe"
  echo "  Microsoft Visual C++ 런타임을 내려받습니다…"
  curl -fsSL -o "$file" "https://aka.ms/vs/17/release/vc_redist.x64.exe" || { echo "  ✘ 내려받기 실패 (인터넷 연결 확인)"; return 1; }
  echo "  설치합니다. 허용 여부를 묻는 창이 뜨면 [예]를 누르세요."
  # MSYS2_ARG_CONV_EXCL : Git Bash가 /install 같은 옵션을 폴더 경로로 바꾸지 않게 막음
  MSYS2_ARG_CONV_EXCL='*' "$file" /install /passive /norestart
  rm -f "$file"
  # 설치 프로그램의 종료 코드는 Git Bash에서 잘려 보이므로, 성공 여부는 실행 엔진을 다시 돌려서 확인한다
  return 0
}

# 실행 엔진 확인 → 안 되면 자동 설치 → 다시 확인
ensure_workerd() {
  workerd_ok && return 0
  echo "  로컬 실행 엔진(workerd)이 실행되지 않습니다. Visual C++ 런타임이 필요합니다."
  if install_vcredist && workerd_ok; then
    echo "  ✔ Visual C++ 런타임 설치 완료"
    return 0
  fi
  vcredist_help
  return 1
}
