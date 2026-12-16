"""웹사이트 문구 만들기.

- AI 모드: 수강생 본인의 Claude API 키로 Claude가 모든 페이지의 문구를 한 번에 씁니다.
- 예시 모드: API 키 없이 입력값만으로 예시 문구를 채웁니다 (디자인 미리보기용 · 무료).

사이트 내용(site)은 이런 모양입니다.
{"site": {"name", "tagline", "footer"},
 "pages": [{"key", "nav", "hero": {"kicker", "title", "sub", "button", "image"},
            "sections": [{"kind", "kicker", "title", "body", "button", "image",
                          "items": [{"title", "desc", "meta", "price"}]}]}]}
"""

import base64
import re
import json

import anthropic

from .catalog import GOALS, PAGES, PERSONALITIES

MODEL = "claude-opus-5-5"
KINDS = ["text", "split", "cards", "list", "steps", "stats", "quote", "faq", "gallery", "contact", "cta"]
KIND_NAMES = {"text": "글", "split": "사진 + 글", "cards": "카드", "list": "목록 · 가격", "steps": "진행 순서",
              "stats": "숫자 실적", "quote": "후기", "faq": "자주 묻는 질문", "gallery": "사진 모음",
              "contact": "연락처", "cta": "행동 버튼"}

ITEM = {"type": "object", "properties": {k: {"type": "string"} for k in ("title", "desc", "meta", "price")},
        "required": ["title", "desc", "meta", "price"], "additionalProperties": False}


def _schema(page_keys, photo_slots):
    image = {"type": "string", "enum": ["none", *photo_slots]}
    section = {
        "type": "object",
        "properties": {"kind": {"type": "string", "enum": KINDS}, "kicker": {"type": "string"},
                       "title": {"type": "string"}, "body": {"type": "string"}, "button": {"type": "string"},
                       "image": image, "items": {"type": "array", "items": ITEM}},
        "required": ["kind", "kicker", "title", "body", "button", "image", "items"], "additionalProperties": False,
    }
    hero = {"type": "object", "properties": {"kicker": {"type": "string"}, "title": {"type": "string"},
                                             "sub": {"type": "string"}, "button": {"type": "string"}, "image": image},
            "required": ["kicker", "title", "sub", "button", "image"], "additionalProperties": False}
    page = {"type": "object",
            "properties": {"key": {"type": "string", "enum": page_keys}, "nav": {"type": "string"},
                           "hero": hero, "sections": {"type": "array", "items": section}},
            "required": ["key", "nav", "hero", "sections"], "additionalProperties": False}
    site = {"type": "object", "properties": {"name": {"type": "string"}, "tagline": {"type": "string"},
                                             "footer": {"type": "string"}},
            "required": ["name", "tagline", "footer"], "additionalProperties": False}
    return {"type": "object", "properties": {"site": site, "pages": {"type": "array", "items": page}},
            "required": ["site", "pages"], "additionalProperties": False}


SYSTEM = """당신은 한국어 웹사이트 기획자이자 카피라이터입니다. 받은 자료로 여러 페이지짜리 홈페이지의 문구를 씁니다.
사이트는 위쪽 메뉴(카테고리)로 페이지를 오가는 일반 홈페이지이고, 잡지처럼 여백이 넉넉하고 사진이 큰 고급스러운 디자인에 들어갑니다.

규칙:
- 요청한 페이지만, 요청한 순서대로 만듭니다. nav 는 메뉴에 보일 짧은 이름(2~6자).
- 모든 글은 한국어. 영어 단어는 꼭 필요할 때만.
- hero.title 은 짧고 인상적으로(줄바꿈은 \\n, 한 줄 14자 안팎). sub 는 한두 문장.
- 섹션 kind 별로 쓰는 칸:
  text(kicker, title, body) / split(kicker, title, body, image, items=핵심 포인트 0~4개는 title만) /
  cards(kicker, title, items 3~6개: title, desc, meta는 선택) / list(kicker, title, items: title, desc, meta, price) /
  steps(kicker, title, items 3~5개: title, desc) / stats(title, items: title=숫자, desc=설명) /
  quote(kicker, title, items: desc=후기, title=이름, meta=상품 · 과정) / faq(title, items: title=질문, desc=답) /
  gallery(kicker, title, body) / contact(kicker, title, body) / cta(title, body, button).
  쓰지 않는 칸은 "" 또는 [] 로 둡니다. body 의 문단 구분은 \\n\\n.
- 자료에 없는 숫자 · 수상 · 후기 · 가격 · 경력을 지어내지 마세요. 없으면 stats/quote 섹션을 빼고, price 는 "" 로 둡니다.
  예외: 상품 · 강의 이름과 설명처럼 자료에서 자연스럽게 정리할 수 있는 것은 써도 됩니다.
- 연락처(전화 · 주소 등)는 본문에 쓰지 마세요. contact 섹션과 사이트 아래쪽에 자동으로 들어갑니다.
- image 는 받은 사진 칸(p1, p2 …) 중 그 자리에 맞는 것을 고르고, 없으면 "none". 같은 사진을 너무 여러 번 쓰지 마세요.
- 한 페이지에 섹션 3~6개. 홈 페이지는 다른 페이지로 자연스럽게 이어지게 쓰세요.
- site.footer 는 사이트 맨 아래 한두 문장 소개."""


def _brief(answers, pages):
    p = PERSONALITIES.get(answers.get("personality"), PERSONALITIES["professional"])
    goals = [GOALS[g]["name"] for g in answers.get("goals") or [] if g in GOALS]
    lines = [f"사이트 주제: {answers.get('topic') or '없음'}",
             f"사이트 이름: {answers.get('title') or '(자료를 보고 지어 주세요)'}",
             f"사이트 목적: {', '.join(goals) or '소개'}",
             f"브랜드 성격: {p['name']} — 말투: {p['tone']}",
             "만들 페이지(순서대로):"]
    for k in pages:
        lines.append(f"- {k} ({PAGES[k]['name']}): {PAGES[k]['guide']}")
    info = answers.get("info") or {}
    for key, label in [("about", "소개 · 자세한 설명"), ("items", "상품 · 강의 · 서비스 목록과 가격"),
                       ("proof", "실적 · 후기 (있는 그대로)"), ("extra", "그 밖에 꼭 넣을 내용")]:
        v = (info.get(key) or "").strip()
        if v:
            lines.append(f"\n[{label}]\n{v}")
    have = [k for k, v in (answers.get("contact") or {}).items() if str(v).strip()]
    if have:
        lines.append(f"\n받은 연락처 · 링크 종류: {', '.join(have)} (본문에는 쓰지 말 것)")
    return "\n".join(lines)


PRICE_IN, PRICE_OUT = 4.0, 20.0  # Claude 요금 (1백만 토큰당 달러). 실제 청구는 Claude 콘솔에서 확인
USD_KRW = 1450


def cost_usd(usage):
    cin = (usage.input_tokens or 0) + (getattr(usage, "cache_creation_input_tokens", 0) or 0) * 1.25 \
        + (getattr(usage, "cache_read_input_tokens", 0) or 0) * 0.1
    return round(cin * PRICE_IN / 1e6 + (usage.output_tokens or 0) * PRICE_OUT / 1e6, 4)


def write_with_claude(api_key, answers, pages, photos):
    """photos: [(slot, mime, bytes)] → (site, 비용 달러)"""
    content = []
    for slot, mime, data in photos[:8]:  # AI는 앞의 8장까지 보고 자리를 고릅니다 (비용 절약)
        content.append({"type": "text", "text": f"[사진 칸 {slot}]"})
        content.append({"type": "image", "source": {"type": "base64", "media_type": mime,
                                                    "data": base64.b64encode(data).decode()}})
    slots = [s for s, _, _ in photos]
    content.append({"type": "text", "text": _brief(answers, pages) + f"\n\n받은 사진 칸: {', '.join(slots) or '없음'}"})
    client = anthropic.Anthropic(api_key=api_key)
    # 여러 페이지를 한 번에 쓰느라 답이 길어서, 조금씩 받아 오는 방식(스트리밍)으로 요청합니다.
    with client.beta.messages.stream(
        model=MODEL, max_tokens=32000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        system=SYSTEM,
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": _schema(pages, slots)}},
        messages=[{"role": "user", "content": content}],
    ) as stream:
        response = stream.get_final_message()
    if response.stop_reason == "refusal":
        raise RuntimeError("AI가 이 자료로는 문구를 쓰지 않았어요. 자료 내용을 확인해 주세요.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("문구가 너무 길어 중간에 끊겼어요. 페이지 수나 자료를 조금 줄여서 다시 해 주세요.")
    text = next(b.text for b in response.content if b.type == "text")
    site = tidy(json.loads(text), answers, pages, slots)
    return site, cost_usd(response.usage)


def tidy(site, answers, pages, slots):
    """AI 결과를 고른 페이지 순서에 맞추고, 빠진 페이지는 예시 문구로 채웁니다."""
    got = {p["key"]: p for p in site.get("pages", []) if p.get("key") in pages}
    sample = write_sample(answers, pages, slots)
    sample_pages = {p["key"]: p for p in sample["pages"]}
    site["pages"] = [got.get(k) or sample_pages[k] for k in pages]
    if answers.get("title"):
        site.setdefault("site", {})["name"] = answers["title"]
    return site


# ───────────── 예시 문구 (무료 미리보기) ─────────────
def _sec(kind, **kw):
    s = {"kind": kind, "kicker": "", "title": "", "body": "", "button": "", "image": "none", "items": []}
    s.update(kw)
    return s


def _it(title, desc="", meta="", price=""):
    return {"title": title, "desc": desc, "meta": meta, "price": price}


def _lines(text):
    return [t.strip(" -·•\t") for t in (text or "").splitlines() if t.strip(" -·•\t")]


def write_sample(answers, pages, slots):
    info = answers.get("info") or {}
    topic = (answers.get("topic") or "우리").strip()
    name = (answers.get("title") or topic).strip()
    about = (info.get("about") or "").strip()
    pics = list(slots) or []
    pic = lambda i: pics[i % len(pics)] if pics else "none"

    rows = []
    for line in _lines(info.get("items")):
        # "이름, 설명, 199,000원" → 가격(숫자+원 · 무료)을 먼저 떼고, 나머지를 이름 / 설명으로
        m = ([None] + list(re.finditer(r"(?:월\s*)?\d[\d,.]*\s*(?:만\s*)?원|무료", line)))[-1]  # 맨 뒤 가격
        price = m.group(0).strip() if m else ""
        rest = (line[:m.start()] + line[m.end():]) if m else line
        parts = [p.strip() for p in re.split(r"\s*[,|/]\s+|\s+-\s+|\s*:\s+|,(?!\d)", rest) if p.strip(" ,")]
        rows.append(_it(parts[0] if parts else line, ", ".join(parts[1:]), "", price))
    reviews = []
    for r in _lines(info.get("proof")):
        if re.search(r"\d", r) and not re.search(r"[\"“”']", r):
            continue  # "누적 1,200명" 같은 실적 숫자는 후기가 아니라서 빼요
        text, _, who = r.rpartition(" - ") if " - " in r else (r, "", "")
        reviews.append(_it(who.strip() or "고객 후기", text.strip().strip("\"“”'")))

    def items_or(defaults):
        return rows[:6] if rows else defaults

    hero = lambda kicker, title, sub, button="자세히 보기", i=0: {"kicker": kicker, "title": title, "sub": sub,
                                                               "button": button, "image": pic(i)}
    made = {
        "home": {"hero": hero(topic, f"{name}에\n오신 것을 환영합니다", about[:80] or f"{topic}의 시작, {name}와 함께 차근차근 만들어 가요.", "둘러보기"),
                 "sections": [
                     _sec("split", kicker="우리를 소개합니다", title=f"{name}는\n이런 곳이에요",
                          body=about or f"{name}는 {topic}을(를) 더 쉽고 즐겁게 만나도록 돕습니다.\n\n처음 오신 분도 편하게 시작할 수 있도록 하나하나 정성껏 안내해 드려요.",
                          image=pic(1), items=[_it("처음이어도 쉽게"), _it("꼼꼼한 안내"), _it("끝까지 함께")]),
                     _sec("cards", kicker="우리의 강점", title="왜 많은 분들이\n선택할까요?",
                          items=[_it("한눈에 쉬운 안내", "복잡한 내용도 순서대로 쉽게 풀어 드립니다."),
                                 _it("믿을 수 있는 품질", "작은 것 하나까지 직접 확인하고 준비합니다."),
                                 _it("끝까지 책임", "시작부터 마무리까지 곁에서 도와드립니다.")]),
                     _sec("list", kicker="대표 프로그램", title="지금 많이 찾는 것",
                          items=items_or([_it("대표 프로그램 1", "가장 인기 있는 프로그램을 소개해 주세요."),
                                          _it("대표 프로그램 2", "두 번째 프로그램의 설명이 들어갑니다.")])[:3]),
                     *([_sec("quote", kicker="이용 후기", title="먼저 경험한 분들의 이야기", items=reviews[:3])] if reviews else []),
                     _sec("cta", title="지금 바로 시작해 보세요", body="궁금한 점은 언제든 편하게 물어봐 주세요.", button="문의하기"),
                 ]},
        "about": {"hero": hero("소개", f"{name}를\n소개합니다", f"{topic}에 진심인 사람들이 모였습니다.", "함께하기", 1),
                  "sections": [
                      _sec("split", kicker="우리의 이야기", title="작은 마음에서\n시작했습니다",
                           body=about or "더 많은 분들이 쉽고 편하게 시작할 수 있으면 좋겠다는 마음으로 시작했습니다.\n\n지금도 그 마음 그대로, 한 분 한 분을 소중히 생각합니다.", image=pic(2)),
                      _sec("cards", kicker="우리가 지키는 것", title="세 가지 약속",
                           items=[_it("정직", "보여 드린 그대로 약속을 지킵니다."), _it("정성", "작은 부분까지 마음을 다합니다."),
                                  _it("성장", "함께 더 나아지는 길을 찾습니다.")]),
                      _sec("cta", title="함께 이야기 나눠요", body="어떤 것이든 편하게 문의해 주세요.", button="문의하기"),
                  ]},
        "courses": {"hero": hero("강의", "배우고 싶은 것을\n찾아보세요", "처음 시작하는 분부터 한 단계 더 나아가고 싶은 분까지.", "강의 보기", 2),
                    "sections": [
                        _sec("list", kicker="강의 목록", title="지금 들을 수 있는 강의",
                             items=items_or([_it("입문 과정", "처음 시작하는 분을 위한 기초 과정", "4주 · 온라인"),
                                             _it("실전 과정", "배운 것을 바로 써 보는 실습 중심 과정", "6주 · 온라인"),
                                             _it("1:1 코칭", "내 상황에 맞춘 개인 맞춤 지도", "상담 후 결정")])),
                        _sec("steps", kicker="수업 방법", title="이렇게 진행돼요",
                             items=[_it("신청", "원하는 강의를 골라 신청해 주세요."), _it("안내", "시작 전 준비할 것을 알려 드려요."),
                                    _it("수업", "영상과 실습으로 차근차근 배워요."), _it("피드백", "막히는 부분은 질문으로 해결해요.")]),
                        _sec("faq", title="자주 묻는 질문",
                             items=[_it("완전 처음인데 따라갈 수 있나요?", "네, 기초부터 차근차근 알려 드려요."),
                                    _it("수업은 언제 볼 수 있나요?", "신청 후 안내해 드리는 기간 동안 언제든 볼 수 있어요.")]),
                        _sec("cta", title="지금 신청하세요", body="자리가 정해져 있는 강의는 빨리 마감될 수 있어요.", button="수강 신청"),
                    ]},
        "services": {"hero": hero("서비스", "필요한 것을\n맡겨 주세요", "상황에 꼭 맞는 방법으로 도와드립니다.", "서비스 보기", 2),
                     "sections": [
                         _sec("list", kicker="서비스 안내", title="이런 서비스를 해요",
                              items=items_or([_it("기본 서비스", "가장 많이 찾으시는 기본 서비스예요."),
                                              _it("맞춤 서비스", "상담 후 필요한 만큼 맞춰 드려요.")])),
                         _sec("steps", kicker="진행 순서", title="이렇게 진행됩니다",
                              items=[_it("상담", "원하시는 내용을 들어요."), _it("제안", "가장 알맞은 방법을 알려 드려요."),
                                     _it("진행", "약속한 대로 꼼꼼하게 진행해요."), _it("마무리", "끝난 뒤에도 챙겨 드려요.")]),
                         _sec("cta", title="상담부터 시작해 보세요", body="부담 없이 문의해 주세요.", button="상담 신청"),
                     ]},
        "shop": {"hero": hero("상품", "정성껏 고른\n상품을 만나 보세요", "직접 써 보고 자신 있게 권하는 것만 모았습니다.", "구매하기", 3),
                 "sections": [
                     _sec("list", kicker="상품 목록", title="지금 만나 볼 수 있어요",
                          items=items_or([_it("대표 상품", "가장 사랑받는 상품이에요."), _it("새로 나온 상품", "이번에 새로 준비했어요.")])),
                     _sec("cards", kicker="구매 안내", title="알아 두세요",
                          items=[_it("배송", "주문 후 순서대로 보내 드려요."), _it("교환 · 환불", "받으신 뒤 문제가 있으면 바로 알려 주세요."),
                                 _it("결제", "구매 링크에서 편하게 결제할 수 있어요.")]),
                     _sec("cta", title="지금 구매하세요", body="궁금한 점은 문의해 주세요.", button="구매하러 가기"),
                 ]},
        "gallery": {"hero": hero("갤러리", "사진으로\n만나 보세요", f"{name}의 모습을 담았습니다.", "둘러보기", 4),
                    "sections": [_sec("gallery", kicker="사진 모음", title="우리의 순간들", body="사진을 누르면 크게 볼 수 있어요."),
                                 _sec("cta", title="직접 와서 보세요", body="언제든 환영합니다.", button="오시는 길")]},
        "blog": {"hero": hero("소식", "새로운 소식을\n전해 드려요", "알아 두면 좋은 이야기와 소식을 올립니다.", "소식 보기", 5),
                 "sections": [_sec("cards", kicker="최근 소식", title="이런 이야기를 나눠요",
                                   items=[_it("처음 시작하는 분께 드리는 안내", "시작하기 전에 알아 두면 좋은 것들을 정리했어요.", "안내"),
                                          _it("자주 받는 질문 모음", "많이 물어보시는 내용을 한곳에 모았어요.", "도움말"),
                                          _it("새 소식", "새롭게 준비한 소식을 전해 드려요.", "소식")]),
                              _sec("cta", title="소식을 놓치지 마세요", body="채널을 구독하시면 새 소식을 바로 받아 볼 수 있어요.", button="문의하기")]},
        "reviews": {"hero": hero("후기", "먼저 경험한 분들의\n이야기", "솔직한 후기를 그대로 전해 드립니다.", "후기 보기", 6),
                    "sections": [_sec("quote", kicker="이용 후기", title="고객님들의 목소리", items=reviews)] if reviews else
                    [_sec("text", title="후기를 기다리고 있어요", body="이용해 보신 분들의 이야기를 이곳에 소개할 예정이에요.")]},
        "faq": {"hero": hero("자주 묻는 질문", "궁금한 점을\n모았어요", "더 궁금한 점은 언제든 문의해 주세요.", "문의하기", 7),
                "sections": [_sec("faq", title="자주 묻는 질문",
                                  items=[_it("처음인데 괜찮을까요?", "네, 처음 오신 분도 쉽게 이용할 수 있도록 안내해 드려요."),
                                         _it("어떻게 신청하나요?", "위쪽 신청 버튼이나 연락처로 문의해 주세요."),
                                         _it("취소 · 변경할 수 있나요?", "미리 알려 주시면 도와드려요."),
                                         _it("상담은 무료인가요?", "첫 상담은 부담 없이 받아 보실 수 있어요.")]),
                             _sec("cta", title="원하는 답이 없나요?", body="편하게 물어봐 주세요.", button="문의하기")]},
        "booking": {"hero": hero("예약", "원하는 날짜에\n예약하세요", "간단한 순서로 예약할 수 있어요.", "예약하기", 8),
                    "sections": [_sec("steps", kicker="예약 방법", title="세 단계면 끝나요",
                                      items=[_it("날짜 고르기", "원하는 날짜와 시간을 정해요."), _it("예약 신청", "예약 버튼을 눌러 신청해요."),
                                             _it("확인 연락", "확정 안내를 보내 드려요.")]),
                                 _sec("list", kicker="예약 항목", title="이런 예약을 받아요",
                                      items=items_or([_it("기본 예약", "가장 많이 찾는 예약이에요.", "1시간")])),
                                 _sec("cta", title="지금 예약하세요", body="원하는 시간이 빨리 찰 수 있어요.", button="예약하기")]},
        "contact": {"hero": hero("연락처", "언제든\n연락 주세요", "궁금한 점은 편하게 물어봐 주세요.", "문의하기", 9),
                    "sections": [_sec("contact", kicker="문의하기", title="이렇게 연락할 수 있어요", body="아래 방법 중 편한 것으로 연락 주세요. 빠르게 답해 드릴게요."),
                                 _sec("faq", title="문의 전에 확인하세요",
                                      items=[_it("답변은 언제 받을 수 있나요?", "운영 시간 안에 순서대로 답해 드려요."),
                                             _it("찾아가도 되나요?", "미리 연락 주시면 더 편하게 안내해 드려요.")])]},
    }
    out = []
    for k in pages:
        page = made[k]
        out.append({"key": k, "nav": PAGES[k]["name"], "hero": page["hero"], "sections": page["sections"]})
    return {"site": {"name": name, "tagline": f"{topic} · {name}",
                     "footer": about[:90] if about else f"{name} — {topic}의 즐거움을 함께 나눕니다."},
            "pages": out}
