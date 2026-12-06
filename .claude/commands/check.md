프로젝트 실행 준비 상태를 점검해줘. 값은 절대 출력하지 말고 존재 여부만 확인해. 명령어는 Windows Git Bash 기준(맥이면 scripts/mac/)으로 안내해.

1. `git --version`, `node --version`, `npm --version` (파이썬 · uv는 필요 없다)
2. `node node_modules/wrangler/bin/wrangler.js --version` 이 되는지 → 안 되면 `bash scripts/setup.sh`
3. `node scripts/build-site.js` 로 site 폴더 검사
4. `.dev.vars` 에 `OPENAI_API_KEY` 항목이 비어 있는지 여부만
5. `scripts/*.sh` CRLF 여부 (`grep -c $'\r' scripts/*.sh` 가 0인지)
6. `wrangler.jsonc` 에 `disable_python_external_sdk` 와 `build` 설정이 있는지
7. `site.json` 의 lucky_items 에 url 이 있는데 affiliate_notice 가 비어 있지 않은지

결과를 ✅/⚠️ 표로 정리하고, ⚠️ 항목은 해결 방법을 함께 알려줘.
