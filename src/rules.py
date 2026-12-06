"""
운세 규칙 (코드가 계산하는 부분)

  띠 · 별자리 · 오늘의 점수 · 행운의 숫자 · 타로 카드 · 궁합 점수는 여기서 정해집니다.
  AI는 이 결과를 받아서 "해석하는 글"만 씁니다.  → 판단은 코드, 해석은 AI

  같은 사람이 같은 날 다시 봐도 결과가 같도록, 생년월일 + 날짜로 만든 "씨앗(seed)"으로 계산합니다.
"""

import hashlib
import random
from datetime import date

# ── 띠 (12지) ──────────────────────────────────
ANIMALS = ["쥐", "소", "호랑이", "토끼", "용", "뱀", "말", "양", "원숭이", "닭", "개", "돼지"]
ANIMAL_EMOJI = ["🐭", "🐮", "🐯", "🐰", "🐲", "🐍", "🐴", "🐑", "🐵", "🐔", "🐶", "🐷"]

# ── 별자리 : (이름, 이모지, 원소, 끝나는 월, 끝나는 일) ──
SIGNS = [
    ("염소자리", "♑", "흙", 1, 19), ("물병자리", "♒", "공기", 2, 18), ("물고기자리", "♓", "물", 3, 20),
    ("양자리", "♈", "불", 4, 19), ("황소자리", "♉", "흙", 5, 20), ("쌍둥이자리", "♊", "공기", 6, 21),
    ("게자리", "♋", "물", 7, 22), ("사자자리", "♌", "불", 8, 22), ("처녀자리", "♍", "흙", 9, 22),
    ("천칭자리", "♎", "공기", 10, 22), ("전갈자리", "♏", "물", 11, 21), ("사수자리", "♐", "불", 12, 21),
    ("염소자리", "♑", "흙", 12, 31),
]

CATEGORIES = ["총운", "금전운", "연애운", "건강운", "직장운"]
COLORS = [("빨강", "#e5484d"), ("주황", "#f76b15"), ("노랑", "#f5c518"), ("초록", "#30a46c"), ("하늘", "#3fa9f5"),
          ("파랑", "#3e63dd"), ("보라", "#8e4ec6"), ("분홍", "#e93d82"), ("하양", "#f5f5f5"), ("검정", "#222222"),
          ("금색", "#d4a72c"), ("은색", "#b8bcc4")]
DIRECTIONS = ["동쪽", "서쪽", "남쪽", "북쪽", "남동쪽", "남서쪽", "북동쪽", "북서쪽"]

# ── 타로 메이저 아르카나 22장 : (이름, 정방향 키워드, 역방향 키워드) ──
TAROT = [
    ("0 바보", "새로운 시작, 자유, 모험", "무모함, 준비 부족"),
    ("I 마법사", "의지, 능력, 실행", "속임수, 미루기"),
    ("II 여사제", "직감, 지혜, 기다림", "비밀, 판단 흐림"),
    ("III 여황제", "풍요, 돌봄, 결실", "의존, 과잉"),
    ("IV 황제", "안정, 책임, 리더십", "고집, 통제"),
    ("V 교황", "조언, 전통, 신뢰", "형식, 고정관념"),
    ("VI 연인", "사랑, 선택, 조화", "갈등, 망설임"),
    ("VII 전차", "전진, 승리, 의지", "방향 상실, 조급함"),
    ("VIII 힘", "용기, 인내, 부드러운 힘", "자신감 부족, 감정 기복"),
    ("IX 은둔자", "성찰, 탐구, 혼자만의 시간", "고립, 회피"),
    ("X 운명의 수레바퀴", "전환점, 행운, 흐름", "타이밍 어긋남, 반복"),
    ("XI 정의", "균형, 공정, 결정", "불균형, 미룬 결정"),
    ("XII 매달린 사람", "관점 전환, 잠시 멈춤", "헛수고, 정체"),
    ("XIII 죽음", "끝과 새로운 시작, 변화", "변화 거부, 미련"),
    ("XIV 절제", "조화, 절제, 회복", "과함, 불균형"),
    ("XV 악마", "유혹, 집착, 욕망", "속박에서 벗어남"),
    ("XVI 탑", "갑작스러운 변화, 깨달음", "변화 지연, 불안"),
    ("XVII 별", "희망, 치유, 영감", "실망, 자신감 하락"),
    ("XVIII 달", "불확실, 상상, 직감", "오해가 풀림, 혼란 정리"),
    ("XIX 태양", "성공, 기쁨, 활력", "잠깐의 흐림, 과신"),
    ("XX 심판", "부활, 소식, 결단", "망설임, 자기비판"),
    ("XXI 세계", "완성, 성취, 마무리", "미완성, 마지막 한 걸음"),
]
TAROT_EMOJI = ["🃏", "🪄", "🌙", "🌾", "👑", "📿", "💞", "🏇", "🦁", "🏮", "🎡", "⚖️",
               "🙃", "🦋", "🍷", "⛓️", "🗼", "⭐", "🌕", "☀️", "📯", "🌍"]

# ── 띠 궁합 (전통 규칙) ─────────────────────────
SAMHAP = [{8, 0, 4}, {11, 3, 7}, {2, 6, 10}, {5, 9, 1}]     # 삼합 : 신자진 · 해묘미 · 인오술 · 사유축
YUKHAP = [{0, 1}, {2, 11}, {3, 10}, {4, 9}, {5, 8}, {6, 7}]  # 육합
ELEMENT_GOOD = [{"불", "공기"}, {"흙", "물"}]                 # 별자리 원소 궁합


def rng(*parts):
    """같은 입력이면 항상 같은 결과가 나오는 난수 (생년월일 + 날짜로 씨앗 만들기)"""
    seed = hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()
    return random.Random(int(seed[:16], 16))


def animal_of(birth):
    """띠 : 입춘(2월 4일 무렵) 전에 태어났으면 앞 해의 띠"""
    year = birth.year - 1 if (birth.month, birth.day) < (2, 4) else birth.year
    i = (year - 4) % 12
    return {"index": i, "name": ANIMALS[i], "emoji": ANIMAL_EMOJI[i], "early_year": birth.month <= 2 and (birth.month, birth.day) < (2, 4)}


def sign_of(birth):
    for name, emoji, element, m, d in SIGNS:
        if (birth.month, birth.day) <= (m, d):
            return {"name": name, "emoji": emoji, "element": element}
    return {"name": "염소자리", "emoji": "♑", "element": "흙"}


def age_of(birth, today):
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def today_fortune(birth, today, lucky_items):
    r = rng("today", birth.isoformat(), today.isoformat())
    scores = {c: r.randint(48, 97) for c in CATEGORIES}
    scores["총운"] = round(sum(scores[c] for c in CATEGORIES[1:]) / 4 + r.randint(-3, 3))
    color = r.choice(COLORS)
    lucky = {
        "color": color[0], "color_hex": color[1],
        "number": r.randint(1, 45),
        "direction": r.choice(DIRECTIONS),
        "item": r.randrange(len(lucky_items)) if lucky_items else None,
    }
    best = max(CATEGORIES[1:], key=lambda c: scores[c])
    worst = min(CATEGORIES[1:], key=lambda c: scores[c])
    return {"scores": scores, "lucky": lucky, "best": best, "worst": worst}


def draw_tarot(birth, today, question):
    """같은 날 같은 질문이면 같은 카드 (운명처럼)"""
    r = rng("tarot", birth.isoformat(), today.isoformat(), question.strip())
    i = r.randrange(len(TAROT))
    upright = r.random() < 0.7
    name, up, rev = TAROT[i]
    return {"index": i, "name": name, "emoji": TAROT_EMOJI[i], "upright": upright,
            "position": "정방향" if upright else "역방향", "keywords": up if upright else rev}


def match_score(birth_a, birth_b):
    a, b = animal_of(birth_a), animal_of(birth_b)
    sa, sb = sign_of(birth_a), sign_of(birth_b)
    ia, ib = a["index"], b["index"]
    score, notes = 70, []
    if any({ia, ib} <= g for g in SAMHAP) and ia != ib:
        score += 18; notes.append("띠 삼합 (서로 힘이 되는 사이)")
    elif {ia, ib} in YUKHAP:
        score += 15; notes.append("띠 육합 (잘 맞물리는 짝)")
    elif ia == ib:
        score += 5; notes.append("같은 띠 (닮은 점이 많음)")
    elif (ia - ib) % 12 == 6:
        score -= 20; notes.append("띠 충 (성향이 정반대, 서로 배울 점이 많음)")
    if sa["element"] == sb["element"]:
        score += 8; notes.append(f"별자리 같은 원소 ({sa['element']})")
    elif {sa["element"], sb["element"]} in ELEMENT_GOOD:
        score += 5; notes.append(f"별자리 원소 궁합 좋음 ({sa['element']} + {sb['element']})")
    else:
        score -= 3; notes.append(f"별자리 원소가 다름 ({sa['element']} + {sb['element']})")
    score += rng("match", *sorted([birth_a.isoformat(), birth_b.isoformat()])).randint(-3, 3)
    return {"score": max(35, min(99, score)), "notes": notes,
            "a": {"animal": a, "sign": sa}, "b": {"animal": b, "sign": sb}}
