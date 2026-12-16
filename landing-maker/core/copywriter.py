"""랜딩 문구 만들기.

- AI 모드: 수강생 본인의 Claude API 키로 Claude가 자료를 읽고 기·승·전·결 문구를 씁니다.
- 예시 모드: API 키 없이 입력한 내용만으로 예시 문구를 채웁니다(디자인 미리보기용).
"""

import base64
import json

import anthropic

from .catalog import CATEGORIES, IMAGE_SLOTS

MODEL = "claude-opus-5-5"

# 모든 섹션이 같은 모양을 쓰고, 쓰지 않는 칸은 "" 또는 [] 로 둡니다.
SECTION_SCHEMA = {
    "type": "object",
    "properties": {
        "type": {"type": "string", "enum": ["hero", "worry", "answer", "features", "compare",
                                            "proof", "audience", "offer", "cta"]},
        "kicker": {"type": "string"},
        "title": {"type": "string"},
        "sub": {"type": "string"},
        "items": {"type": "array", "items": {"type": "string"}},
        "cards": {"type": "array", "items": {
            "type": "object",
            "properties": {"icon": {"type": "string"}, "title": {"type": "string"}, "desc": {"type": "string"}},
            "required": ["icon", "title", "desc"], "additionalProperties": False}},
        "stats": {"type": "array", "items": {
            "type": "object",
            "properties": {"value": {"type": "string"}, "label": {"type": "string"}},
            "required": ["value", "label"], "additionalProperties": False}},
        "before_title": {"type": "string"},
        "before": {"type": "array", "items": {"type": "string"}},
        "after_title": {"type": "string"},
        "after": {"type": "array", "items": {"type": "string"}},
        "button": {"type": "string"},
        "image": {"type": "string", "enum": ["none", *IMAGE_SLOTS.keys()]},
    },
    "required": ["type", "kicker", "title", "sub", "items", "cards", "stats", "before_title",
                 "before", "after_title", "after", "button", "image"],
    "additionalProperties": False,
}

PAGE_SCHEMA = {
    "type": "object",
    "properties": {
        "page_title": {"type": "string"},
        "thumb_title": {"type": "string"},
        "thumb_sub": {"type": "string"},
        "sections": {"type": "array", "items": SECTION_SCHEMA},
    },
    "required": ["page_title", "thumb_title", "thumb_sub", "sections"],
    "additionalProperties": False,
}

SYSTEM = """당신은 한국어 랜딩페이지 카피라이터입니다. 받은 자료로 세로형 랜딩페이지 문구를 씁니다.

반드시 지킬 순서(기·승·전·결):
1. 기 — 지나가던 사람을 멈춰 세우는 강한 첫 문장. "어? 이거 내 얘긴데?"
2. 승 — 보는 사람의 고민을 짚어 "맞아, 나도 그래" 하고 고개를 끄덕이게.
3. 전 — 해결 방법과 실제 사례로 "이 사람 제대로 아네" 하는 믿음을.
4. 결 — 부담 없이 다음 행동을 권하기.
마음은 관심 → 공감 → 믿음 → 행동 순서로만 움직이게 쓰세요.

규칙:
- 섹션은 요청한 순서와 종류 그대로 만듭니다.
- 강조할 단어는 [대괄호]로 감쌉니다. 한 제목에 한 곳만.
- 제목은 짧고 굵게(줄바꿈은 \\n, 한 줄 12자 안팎). 설명은 한두 문장.
- 자료에 없는 숫자 · 수상 · 후기 · 가격을 지어내지 마세요. 실적 숫자가 없으면 stats 를 비우고 다른 근거를 씁니다.
- 날짜 · 가격 · 링크 문구는 받은 값을 그대로 씁니다.
- image 는 받은 사진 칸 중 섹션에 맞는 것을 고르고, 없으면 "none".
- 섹션별로 쓰는 칸: hero(kicker, title, sub, image) / worry(kicker, title, items=말풍선 3개) /
  answer(kicker, title, sub, cards=단계 3~4개, icon은 이모지 1개) / features(kicker, title, cards 3~5개) /
  compare(title, before_title, before, after_title, after) / proof(kicker, title, sub, stats, items=후기 한 줄) /
  audience(title, items 3~5개) / offer(kicker, title, sub, items) / cta(title, sub, button, image).
  쓰지 않는 칸은 "" 또는 [] 로 둡니다.
- thumb_title 은 썸네일용 짧은 큰 문구(10자 안팎), thumb_sub 는 한 줄 설명."""


def _brief(category_key, info):
    cat = CATEGORIES[category_key]
    lines = [
        f"랜딩 종류: {cat['name']}",
        f"섹션 순서: {', '.join(cat['sections'])}",
    ]
    for key, label in [("subject", cat["labels"]["subject"]), ("tagline", "한 줄 소개"),
                       ("detail", "상세 설명"), ("target", "대상 고객"),
                       ("features", cat["labels"]["features"]), ("offer", cat["labels"]["offer"]),
                       ("proof", "실적 · 후기"), ("date", "날짜 · 시간"), ("tone", "원하는 말투")]:
        value = (info.get(key) or "").strip()
        if value:
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


# Claude Opus 5.5 요금 (1백만 토큰당 달러). 실제 청구는 Claude 콘솔에서 확인하세요.
PRICE_IN, PRICE_OUT = 4.0, 20.0


def cost_usd(usage):
    """응답의 사용량으로 이번 요청 비용(달러)을 계산합니다. 생각(thinking)도 출력에 포함돼요."""
    cin = (usage.input_tokens or 0) + (getattr(usage, "cache_creation_input_tokens", 0) or 0) * 1.25 \
        + (getattr(usage, "cache_read_input_tokens", 0) or 0) * 0.1
    return round(cin * PRICE_IN / 1e6 + (usage.output_tokens or 0) * PRICE_OUT / 1e6, 4)


def _ask(api_key, content, schema, system=SYSTEM):
    client = anthropic.Anthropic(api_key=api_key)
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=system,
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
        messages=[{"role": "user", "content": content}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("AI가 이 자료로는 문구를 쓰지 않았어요. 자료 내용을 확인해 주세요.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("문구가 너무 길어 중간에 끊겼어요. 자료를 조금 줄여서 다시 해 주세요.")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text), cost_usd(response.usage)


def _image_blocks(images):
    blocks = []
    for slot, mime, data in images:
        blocks.append({"type": "text", "text": f"[사진 칸: {slot} — {IMAGE_SLOTS.get(slot, slot)}]"})
        blocks.append({"type": "image", "source": {
            "type": "base64", "media_type": mime, "data": base64.b64encode(data).decode()}})
    return blocks


def write_with_claude(api_key, category_key, info, images, documents):
    """images: [(slot, mime, bytes)], documents: [(name, mime, bytes)] → (page, 비용 달러)"""
    content = []
    for name, mime, data in documents:
        if mime == "application/pdf":
            content.append({"type": "document", "title": name, "source": {
                "type": "base64", "media_type": "application/pdf",
                "data": base64.b64encode(data).decode()}})
        else:
            content.append({"type": "text", "text": f"[첨부 문서: {name}]\n{data.decode('utf-8', 'ignore')}"})
    content += _image_blocks(images)
    slots = ", ".join(s for s, _, _ in images) or "없음"
    content.append({"type": "text", "text": _brief(category_key, info) + f"\n받은 사진 칸: {slots}"})
    page, usd = _ask(api_key, content, PAGE_SCHEMA)
    order = CATEGORIES[category_key]["sections"]
    page["sections"] = [s for s in page["sections"] if s["type"] in order]
    return page, usd


# 사진 한 장으로 자동 완성: AI가 사진을 보고 랜딩 종류 · 이름 · 한 줄 소개까지 정합니다.
QUICK_SCHEMA = {
    **PAGE_SCHEMA,
    "properties": {
        **PAGE_SCHEMA["properties"],
        "category": {"type": "string", "enum": list(CATEGORIES)},
        "subject": {"type": "string"},
        "tagline": {"type": "string"},
    },
    "required": PAGE_SCHEMA["required"] + ["category", "subject", "tagline"],
}

QUICK_SYSTEM = SYSTEM + """

이번에는 사진(과 짧은 메모)만 받습니다. 먼저 사진에 무엇이 있는지 알아보고,
가장 맞는 랜딩 종류(category)를 고른 뒤 그 종류의 섹션 순서대로 문구를 쓰세요.
subject 는 상품 · 가게 · 강의 등의 이름(사진이나 메모에 이름이 없으면 사진을 보고 짓되 과장하지 마세요),
tagline 은 한 줄 소개입니다. 사진만으로 알 수 없는 가격 · 수치 · 후기 · 날짜는 쓰지 말고,
proof 섹션은 숫자 없이 "이런 점을 확인해 보세요" 같은 근거로 채우세요."""


def write_quick(api_key, images, memo, category=None):
    """category 를 주면 그 종류로, 안 주면 AI가 사진을 보고 종류를 고릅니다."""
    orders = "\n".join(f"- {k} ({c['name']}): {', '.join(c['sections'])}" for k, c in CATEGORIES.items())
    content = _image_blocks(images)
    content.append({"type": "text", "text": f"랜딩 종류와 섹션 순서:\n{orders}\n\n메모: {memo or '없음'}\n"
                                            f"받은 사진 칸: {', '.join(s for s, _, _ in images)}"
                                            + (f"\n랜딩 종류는 반드시 {category} 로 정하세요." if category else "")})
    page, usd = _ask(api_key, content, QUICK_SCHEMA, QUICK_SYSTEM)
    if category:
        page["category"] = category
    order = CATEGORIES[page["category"]]["sections"]
    page["sections"] = [s for s in page["sections"] if s["type"] in order]
    return page, usd


def _blank(kind, **kw):
    sec = {"type": kind, "kicker": "", "title": "", "sub": "", "items": [], "cards": [], "stats": [],
           "before_title": "", "before": [], "after_title": "", "after": [], "button": "", "image": "none"}
    sec.update(kw)
    return sec


def write_sample(category_key, info, image_slots):
    """API 없이 입력값만으로 채우는 예시 문구 (디자인 미리보기용)."""
    cat = CATEGORIES[category_key]
    subject = (info.get("subject") or cat["name"]).strip()
    tagline = (info.get("tagline") or "처음이어도 쉽게 시작할 수 있어요").strip()
    date = (info.get("date") or "").strip()
    feats = [f.strip() for f in (info.get("features") or "").splitlines() if f.strip()] or \
        ["핵심만 쉽게", "바로 따라 하는 방법", "실제 사례로 확인", "끝까지 함께하는 관리"]
    offers = [f.strip() for f in (info.get("offer") or "").splitlines() if f.strip()] or ["참여하신 분께 드리는 특별 혜택"]
    target = [t.strip() for t in (info.get("target") or "").splitlines() if t.strip()] or \
        ["처음 시작하는 분", "혼자 해 보다 막힌 분", "시간을 아끼고 싶은 분"]
    pick = lambda *names: next((n for n in names if n in image_slots), "none")
    icons = ["✅", "🚀", "💡", "🎯", "⭐"]
    made = {
        "hero": _blank("hero", kicker=cat["name"], title=f"{subject}\n[지금] 시작하세요", sub=tagline,
                       image=pick("main", "product", "person", "place")),
        "worry": _blank("worry", kicker="혹시 이런 고민", title="하고 계신가요?",
                        items=["어디서부터 시작해야 할지 막막해요", "해 봤는데 결과가 안 나와요", "시간이 너무 오래 걸려요"]),
        "answer": _blank("answer", kicker="그렇다면", title=f"{subject}가\n[정답]입니다", sub=tagline,
                         cards=[{"icon": icons[i % 5], "title": f[:14], "desc": ""} for i, f in enumerate(feats[:4])]),
        "features": _blank("features", kicker=cat["labels"]["features"], title="이것만\n[가져가세요]",
                           cards=[{"icon": icons[i % 5], "title": f, "desc": ""} for i, f in enumerate(feats[:5])]),
        "compare": _blank("compare", title="이렇게\n[달라집니다]", before_title="지금까지는",
                          before=["시간이 오래 걸림", "결과가 들쭉날쭉", "혼자 고민"], after_title=f"{subject}와 함께",
                          after=["빠르게 끝", "늘 같은 품질", "함께 해결"]),
        "proof": _blank("proof", kicker="말로만 하지 않습니다", title="[실제] 결과입니다",
                        sub=(info.get("proof") or "").strip() or "실제 후기와 실적을 넣어 주세요", image=pick("place", "review", "person")),
        "audience": _blank("audience", title="이런 분과\n[함께하고 싶습니다]", items=target[:5]),
        "offer": _blank("offer", kicker=cat["labels"]["offer"], title="[특별 혜택]을\n준비했어요", items=offers[:5]),
        "cta": _blank("cta", title="지금 바로\n[시작하세요]", sub=date or "부담 없이 문의해 주세요",
                      button="신청하기", image=pick("person", "main", "place")),
    }
    return {"page_title": subject, "thumb_title": subject, "thumb_sub": tagline,
            "sections": [made[k] for k in cat["sections"]]}
