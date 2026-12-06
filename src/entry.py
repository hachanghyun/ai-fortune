"""
AI 운세 사이트 - 백엔드 (Cloudflare Python Worker)

  ① 계산 (코드 · rules.py) : 띠 · 별자리 · 오늘의 점수 · 행운의 숫자 · 타로 카드 · 궁합 점수
  ② 해석 (AI)              : ①의 결과를 점술사 말투(site/persona.md)로 풀어 쓴 글

주소(API)
  GET  /api/config    사이트 이름 · 메뉴 · 행운 아이템 (화면 표시용)
  POST /api/fortune   {"mode": "today" | "tarot" | "match", "nickname", "birth", "question", "nickname2", "birth2"}

누구나 들어오는 공개 사이트라 비밀번호는 없습니다. 대신 AI 비용이 새지 않게
  같은 사람 · 같은 날 · 같은 질문은 저장해 둔 답을 다시 쓰고(캐시), 접속자당 횟수와 하루 총 AI 호출 수를 제한합니다.
  제한을 넘으면 AI 없이 코드가 만든 기본 운세를 보여 주므로 사이트는 멈추지 않습니다.
"""

import json
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

from workers import Response, WorkerEntrypoint, fetch

import rules as R
from site_data import PERSONA, SITE  # site 폴더 내용 (scripts/build-site.js 가 만듦)

# ──────────────────────────────────────────────
# 1. 설정
# ──────────────────────────────────────────────
MODELS = ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.2-sol"]  # site.json 의 "model" 에 이 중 하나

MAX_NICKNAME = 10
MAX_QUESTION = 100
RATE_LIMIT = (40, 600)      # 접속자(IP)당 600초에 40번까지 (같은 와이파이는 IP가 같아서 넉넉히 · 내 컴퓨터 테스트는 제외)
DAILY_AI_LIMIT = 3000       # 하루 AI 호출 상한 (서버 한 대 기준 대략치). 넘으면 기본 운세로 대신함
CACHE_SIZE = 3000           # 같은 요청 답변을 기억해 둘 개수

OPENAI_URL = "https://api.openai.com/v1/chat/completions"
KST = timezone(timedelta(hours=9))

# 안전 규칙 : site/persona.md 를 바꿔도 항상 지켜짐
FORTUNE_RULES = """[반드시 지킬 규칙]
- 재미로 보는 운세다. [계산 결과]의 점수 · 카드 · 궁합 점수와 어긋나지 않게 쓴다. 점수가 높으면 밝게, 낮으면 조심할 점과 해결책을 함께 쓴다.
- 죽음 · 사고 · 질병 · 이별 같은 불행을 단정하거나, 특정 날짜에 나쁜 일이 생긴다고 예언하지 않는다.
- 투자 종목 · 도박 · 의료 · 법률 판단은 하지 않는다. 그런 고민에는 전문가와 상의하라고 부드럽게 권한다.
- 고민이 자해 · 극단적 선택 · 위기와 관련되면 운세 대신 따뜻하게 공감하고 자살예방상담전화 109에 바로 연락해 보라고 안내한다.
- 생년월일 숫자를 그대로 쓰지 않는다. 닉네임 외 개인정보를 언급하지 않는다. 차별 · 혐오 표현을 쓰지 않는다.
- 각 항목은 1~2문장으로 짧게, 마지막은 응원으로 끝낸다."""

SCHEMAS = {
    "today": {
        "headline": {"type": "string"},
        "summary": {"type": "string"},
        "details": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["category", "text"],
            "properties": {"category": {"type": "string", "enum": R.CATEGORIES}, "text": {"type": "string"}}}},
        "advice": {"type": "string"},
    },
    "tarot": {"headline": {"type": "string"}, "card_message": {"type": "string"}, "answer": {"type": "string"}, "advice": {"type": "string"}},
    "match": {"headline": {"type": "string"}, "summary": {"type": "string"}, "good": {"type": "string"}, "careful": {"type": "string"}, "tip": {"type": "string"}},
}

TASKS = {
    "today": "[계산 결과]로 {name}님의 오늘의 운세를 써라. headline 은 오늘을 한 줄로 표현한 15자 안팎 제목, summary 는 총운 2문장, details 는 총운 · 금전운 · 연애운 · 건강운 · 직장운 순서로 각 1~2문장, advice 는 행운의 색 · 숫자 · 방향을 활용한 오늘의 한 마디.",
    "tarot": "{name}님이 고민을 말하고 타로 카드 한 장을 뽑았다. headline 은 15자 안팎 제목, card_message 는 이 카드(정/역방향 포함)가 전하는 메시지, answer 는 고민에 대한 답, advice 는 오늘 해 볼 작은 행동 하나.",
    "match": "{name}님과 {name2}님의 궁합을 써라. headline 은 두 사람 관계를 표현한 15자 안팎 제목, summary 는 궁합 점수에 맞는 총평 2문장, good 은 잘 맞는 점, careful 은 조심할 점과 해결책, tip 은 두 사람에게 추천하는 데이트나 활동 하나.",
}


# ──────────────────────────────────────────────
# 2. 공통 도구
# ──────────────────────────────────────────────
def error(message, status):
    return Response.json({"error": message}, status=status)


def today_kst():
    return datetime.now(KST).date()


def parse_birth(value, today):
    try:
        d = date.fromisoformat(str(value or "")[:10])
    except ValueError:
        return None
    return d if date(1920, 1, 1) <= d <= today else None


def clean_name(value):
    name = " ".join(str(value or "").split())[:MAX_NICKNAME]
    return name


_hits, _cache, _daily = {}, {}, {"date": None, "count": 0}


def too_many(ip):
    limit, window = RATE_LIMIT
    now = time.time()
    recent = [t for t in _hits.get(ip, []) if now - t < window]
    blocked = len(recent) >= limit
    if not blocked:
        recent.append(now)
    _hits[ip] = recent
    if len(_hits) > 5000:
        _hits.clear()
    return blocked


def ai_budget_left(today):
    if _daily["date"] != today:
        _daily.update(date=today, count=0)
    return _daily["count"] < DAILY_AI_LIMIT


class APIError(Exception):
    pass


# ──────────────────────────────────────────────
# 3. AI 없이 만드는 기본 운세 (키가 없거나, 하루 상한을 넘었거나, AI가 실패했을 때)
# ──────────────────────────────────────────────
PHRASES = {
    "총운": ["차분하게 숨 고르며 가면 되는 날이에요.", "작은 일부터 하나씩 풀리는 날이에요.", "기운이 활짝 열리는 날이에요!"],
    "금전운": ["오늘은 지갑을 꼭 닫아 두는 게 좋아요.", "계획한 만큼만 쓰면 무난해요.", "생각지 못한 이득이 생길 수 있어요."],
    "연애운": ["말 한마디를 부드럽게 해 보세요.", "가벼운 연락이 분위기를 살려요.", "마음을 표현하기 좋은 날이에요."],
    "건강운": ["무리하지 말고 일찍 쉬어 주세요.", "가벼운 스트레칭이 도움이 돼요.", "몸이 가볍고 컨디션이 좋아요."],
    "직장운": ["실수 없게 한 번 더 확인하세요.", "맡은 일을 꾸준히 하면 인정받아요.", "아이디어가 빛나는 날이에요."],
}


def level(score):
    return 0 if score < 62 else (1 if score < 80 else 2)


def basic_text(mode, name, name2, facts):
    if mode == "today":
        s = facts["scores"]
        return {
            "headline": f"{name}님의 오늘, {facts['best']} 맑음",
            "summary": PHRASES["총운"][level(s["총운"])] + f" 특히 {facts['best']}이 좋아요.",
            "details": [{"category": c, "text": PHRASES[c][level(s[c])]} for c in R.CATEGORIES],
            "advice": f"행운의 색 {facts['lucky']['color']}을 몸에 지니고 {facts['lucky']['direction']}으로 한 걸음!",
        }
    if mode == "tarot":
        c = facts["card"]
        return {"headline": f"{c['name']} 카드가 나왔어요", "card_message": f"{c['position']} {c['name']} : {c['keywords']}",
                "answer": "카드의 키워드를 고민에 하나씩 대어 보세요. 답은 이미 마음속에 있어요.", "advice": "오늘 하나만 작게 실행해 보세요."}
    m = facts["match"]
    return {"headline": f"{name} ♥ {name2} 궁합 {m['score']}점", "summary": " · ".join(m["notes"]),
            "good": "서로의 다른 점이 채워 주는 힘이 돼요.", "careful": "서운한 건 그날 바로 부드럽게 말해요.", "tip": "함께 산책하며 이야기 나눠 보세요."}


# ──────────────────────────────────────────────
# 4. 서버 본체
# ──────────────────────────────────────────────
class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path, method = urlsplit(request.url).path, request.method
        try:
            if path == "/api/config" and method == "GET":
                return self.config()
            if path == "/api/fortune" and method == "POST":
                return await self.fortune(request)
            return error("없는 주소입니다.", 404)
        except APIError as e:
            print(f"[API 오류] {e}")
            return error(str(e), 502)
        except Exception as e:
            print(f"[서버 오류] {type(e).__name__}: {e}")
            return error("잠시 후 다시 시도해 주세요.", 500)

    def secret(self, name):
        return getattr(self.env, name, None) or ""

    def config(self):
        keys = ("site_name", "emoji", "tagline", "fortune_teller", "theme", "menus", "share_text", "lucky_items", "affiliate_notice")
        return Response.json({**{k: SITE.get(k) for k in keys}, "demo": not self.secret("OPENAI_API_KEY"),
                              "today": today_kst().isoformat()})

    async def fortune(self, request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        body = body if isinstance(body, dict) else {}
        today = today_kst()

        # 입력 검사 : 화면에서 보낸 값이라도 서버에서 다시 확인
        mode = body.get("mode")
        if mode not in SITE["menus"]:
            return error("운세 종류를 선택해 주세요.", 400)
        name = clean_name(body.get("nickname"))
        birth = parse_birth(body.get("birth"), today)
        if not name:
            return error("닉네임을 적어 주세요.", 400)
        if not birth:
            return error("생년월일을 확인해 주세요.", 400)
        name2, birth2, question = "", None, ""
        if mode == "match":
            name2, birth2 = clean_name(body.get("nickname2")), parse_birth(body.get("birth2"), today)
            if not name2 or not birth2:
                return error("상대의 닉네임과 생년월일을 적어 주세요.", 400)
        if mode == "tarot":
            question = " ".join(str(body.get("question") or "").split())
            if len(question) < 2:
                return error("타로에게 물어볼 고민을 적어 주세요.", 400)
            if len(question) > MAX_QUESTION:
                return error(f"고민은 {MAX_QUESTION}자 이하로 적어 주세요.", 400)

        host = urlsplit(request.url).hostname or ""
        if host not in ("localhost", "127.0.0.1") and too_many(request.headers.get("CF-Connecting-IP") or "unknown"):
            return error("운세를 너무 많이 봤어요. 10분 뒤에 다시 와 주세요 🐾", 429)

        # ① 계산 (코드)
        facts = {"date": today.isoformat(), "weekday": "월화수목금토일"[today.weekday()] + "요일", "animal": R.animal_of(birth), "sign": R.sign_of(birth), "age": R.age_of(birth, today)}
        if mode == "today":
            facts.update(R.today_fortune(birth, today, SITE["lucky_items"]))
        elif mode == "tarot":
            facts["card"] = R.draw_tarot(birth, today, question)
        else:
            facts["match"] = R.match_score(birth, birth2)

        # ② 해석 (AI) : 같은 날 같은 입력이면 저장해 둔 답 재사용
        key = json.dumps([mode, today.isoformat(), name, birth.isoformat(), name2, birth2 and birth2.isoformat(), question], ensure_ascii=False)
        started, tokens, cached, used_ai = time.time(), 0, False, False
        if key in _cache:
            text, cached, used_ai = _cache[key], True, True
        elif self.secret("OPENAI_API_KEY") and ai_budget_left(today):
            try:
                text, tokens = await self.ask_ai(mode, name, name2, question, facts)
                used_ai = True
                _daily["count"] += 1
                if len(_cache) >= CACHE_SIZE:
                    _cache.clear()
                _cache[key] = text
            except APIError as e:
                print(f"[AI 실패 → 기본 운세] {e}")
                text = basic_text(mode, name, name2, facts)
        else:
            text = basic_text(mode, name, name2, facts)

        seconds = round(time.time() - started, 1)
        print(f"[운세] {mode} · {'AI' if used_ai else '기본'}{' (저장된 답)' if cached else ''} · {seconds}초 · {tokens:,} 토큰 · 오늘 AI {_daily['count']}회")

        item = None
        if mode == "today" and facts["lucky"]["item"] is not None:
            item = SITE["lucky_items"][facts["lucky"]["item"]]
        return Response.json({
            "mode": mode, "nickname": name, "nickname2": name2, "facts": facts, "text": text, "lucky_item": item,
            "ai": used_ai, "cached": cached, "model": SITE["model"] if used_ai else "기본 운세",
            "seconds": seconds, "tokens": tokens,
        })

    async def ask_ai(self, mode, name, name2, question, facts):
        props = SCHEMAS[mode]
        schema = {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}
        system = f"{PERSONA}\n\n{FORTUNE_RULES}"
        user = TASKS[mode].format(name=name, name2=name2)
        if question:
            user += f"\n\n[고민]\n{question}"
        user += "\n\n[계산 결과]\n" + json.dumps(facts, ensure_ascii=False)

        model = SITE["model"] if SITE["model"] in MODELS else MODELS[0]
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_completion_tokens": 1500,
            "response_format": {"type": "json_schema", "json_schema": {"name": f"fortune_{mode}", "strict": True, "schema": schema}},
        }
        if self.secret("AI_REASONING"):
            payload["reasoning_effort"] = self.secret("AI_REASONING")

        resp = await fetch(OPENAI_URL, method="POST", body=json.dumps(payload), headers={
            "Authorization": f"Bearer {self.secret('OPENAI_API_KEY')}", "Content-Type": "application/json"})
        if not resp.ok:
            detail = (await resp.text())[:200]
            hints = {400: f"요청 형식 오류 {detail}", 401: "OpenAI 키가 올바르지 않습니다.",
                     404: f"'{model}' 모델을 쓸 수 없습니다. site/site.json 의 model 을 확인하세요.",
                     429: "OpenAI 사용 한도 초과 또는 크레딧 부족입니다."}
            raise APIError(f"AI 호출 실패 ({resp.status}) {hints.get(resp.status, detail)}")

        data = await resp.json()
        try:
            text = json.loads(data["choices"][0]["message"]["content"] or "{}")
        except ValueError:
            raise APIError("AI 답변을 읽지 못했습니다.")
        if not all(text.get(k) for k in props):
            raise APIError("AI 답변이 비어 있습니다.")
        if mode == "today":  # 항목 순서 · 빠진 항목 정리
            by_cat = {d.get("category"): str(d.get("text", ""))[:300] for d in text["details"] if isinstance(d, dict)}
            text["details"] = [{"category": c, "text": by_cat.get(c) or PHRASES[c][level(facts["scores"][c])]} for c in R.CATEGORIES]
        for k in props:
            if isinstance(text[k], str):
                text[k] = text[k][:500]
        return text, (data.get("usage") or {}).get("total_tokens", 0)
