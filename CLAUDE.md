# 프로젝트 안내: 나만의 AI 운세 사이트

사용자는 코딩 경험이 거의 없고 Windows Git Bash(또는 맥 터미널)를 쓴다.
**설명은 쉬운 한국어로, 변경은 작게, 변경 후에는 무엇을 왜 바꿨는지 3줄 이내로 요약**한다.

## 무엇을 하는 서비스인가
공개 운세 사이트 (오늘의 운세 · 타로 · 궁합). 방문자 입력 → ① 계산(코드, `src/rules.py`: 띠(입춘 기준) · 별자리 · 날짜 시드 점수 · 행운 숫자/색/방향/아이템 · 타로 22장 · 띠 삼합/육합/충 + 별자리 원소 궁합) → ② 비용 안전장치(캐시 · IP 제한 · 하루 상한) → ③ 해석(OpenAI, persona.md 말투 + 고정 안전 규칙) → 결과 카드 · 이미지 저장 · 공유 · 행운 아이템(링크 선택).
**Cloudflare에는 프론트엔드(public)와 백엔드(src)만 올린다. DB는 쓰지 않는다. 비밀번호 잠금은 없다(공개 서비스).** 방문자 정보는 서버 · 로그에 저장하지 않는다.

## 구조
- `site/site.json` · `site/persona.md` : 사용자가 고치는 곳
- `scripts/build-site.js` : site 폴더 검사(JSON 줄 번호 안내) → `src/site_data.py` 생성 + `public/index.html`의 SITE-META(제목 · og 태그) 교체. `wrangler.jsonc`의 `build`로 dev/deploy 때 자동 실행. `src/site_data.py`는 직접 고치지 않는다
- `src/rules.py` : 운세 계산. 같은 입력 · 같은 날이면 항상 같은 결과(`rng` 시드)
- `src/entry.py` : `SCHEMAS`(모드별 JSON 스키마), `TASKS`(모드별 지시), `FORTUNE_RULES`(안전 규칙), `basic_text`(AI 없는 기본 운세), `_cache`, `too_many`, `ai_budget_left`
- `public/` : 화면. 결과 이미지는 캔버스로 직접 그림(`saveImage`)
- `scripts/*.sh` Windows Git Bash용, `scripts/mac/*.sh` 맥용. 동작을 바꿀 때는 양쪽을 함께 고친다. 맥 스크립트는 bash 3.2 호환 유지

## API
- GET /api/config : site_name, emoji, tagline, fortune_teller, theme, menus, share_text, lucky_items, affiliate_notice, demo, today
- POST /api/fortune : {mode: today|tarot|match, nickname, birth(YYYY-MM-DD), question?, nickname2?, birth2?} → {mode, nickname, nickname2, facts, text, lucky_item, ai, cached, model, seconds, tokens}

## 설계 원칙 (바꾸지 말 것)
1. **계산은 코드, 해석은 AI.** 점수 · 카드 · 궁합 점수 · 띠는 rules.py가 정하고 AI는 글만 쓴다. 이런 값을 AI에게 정하게 바꾸지 않는다.
2. AI 호출은 `response_format: json_schema, strict: true`. object마다 `additionalProperties: false` + 모든 속성 required.
3. 안전 규칙(`FORTUNE_RULES`)은 코드에 고정. persona.md는 말투 · 캐릭터만. 불길한 단정 · 투자/의료/법률 판단 금지, 위기 고민은 자살예방상담전화 109 안내.
4. 비용 안전장치(`_cache`, `RATE_LIMIT`, `DAILY_AI_LIMIT`, `MAX_*`, `max_completion_tokens`)를 제거하지 않는다. AI 실패 · 상한 초과 시에도 `basic_text`로 응답해 사이트가 멈추지 않게 한다.
5. 방문자의 닉네임 · 생년월일 · 고민을 로그에 남기거나 저장하지 않는다.
6. 제휴 링크(`lucky_items.url`)가 있으면 `affiliate_notice` 대가 표시 문구를 반드시 보여 준다. 링크는 `rel="sponsored noopener"`.
7. 화면 하단 "재미로 보는 운세" 문구를 지우지 않는다. 화면에 넣는 값은 `esc()`로 처리한다.
8. `wrangler.jsonc`의 `disable_python_external_sdk` 플래그와 `build` 설정, `index.html`의 SITE-META 표시를 지우지 않는다.
9. 사용자 PC에 파이썬 · uv · pywrangler를 설치하게 하지 않는다. wrangler는 스크립트의 `wr`(node로 직접 실행)로만 부른다. pip 패키지는 추가하지 않는다.

## 새 운세 메뉴를 추가할 때 (예: 꿈해몽)
1. `rules.py`에 계산 함수 (점수 · 판정 등 규칙 부분)
2. `entry.py`의 `SCHEMAS` · `TASKS` · `basic_text` · `fortune()`의 facts 계산 분기
3. `build-site.js`의 menus 허용 목록, `app.js`의 `MENU` · 입력칸(`data-only`) · `renderResult` · `saveImage`
4. README 0장 표 · 4-3 체크리스트

## 실행 명령어 (Windows Git Bash 기준 / 맥은 scripts/mac/)
- 첫 설치 `bash scripts/setup.sh` · 로컬 실행 `bash scripts/dev.sh` · 배포 `bash scripts/deploy.sh` · 키만 등록 `bash scripts/secrets.sh`
- site 폴더만 검사 `node scripts/build-site.js`
- PowerShell · cmd 문법이나 `uv run pywrangler`, `npx wrangler`를 안내하지 않는다.

## 규칙
1. **`.dev.vars`의 값을 출력 · 복사 · 커밋하지 않는다.**
2. `deploy.sh` · `secrets.sh`는 사용자가 요청했을 때만 실행한다.
3. 모델은 gpt-6-luna · gpt-6.1-terra · gpt-6.2-sol (2026-11 기준). gpt-5 계열은 2026-12-11 종료. 모르는 모델 이름을 지어내지 않는다.
4. 제휴 링크 관련 정책(대가 표시 문구 등)은 바뀔 수 있으니 공식 안내를 확인하라고 말한다.

## 자주 생기는 오류
| 증상 | 조치 |
|---|---|
| ✘ site 폴더 파일에 고칠 곳이 있습니다 | 안내된 줄의 쉼표 · 따옴표 |
| No module named 'site_data' | `node scripts/build-site.js` |
| No module named 'workers' | `disable_python_external_sdk` 복구 |
| write EOF | Windows Visual C++ 런타임 → `bash scripts/setup.sh` (자동 설치) |
| os error 4551 | 스마트 앱 컨트롤. uv · pywrangler 쓰지 말고 scripts만 |
| 항상 기본 운세 | OPENAI_API_KEY 확인 / 로그의 `[AI 실패 → 기본 운세]` 사유 확인 |
| 운세를 너무 많이 봤어요 (429) | RATE_LIMIT 조정 (배포 주소만 해당) |
