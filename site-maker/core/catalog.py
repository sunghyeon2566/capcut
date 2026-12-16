"""웹사이트제작기의 선택지: 주제 · 목적 · 브랜드 성격 · 색상 팔레트 · 글꼴 조합 · 페이지.

화면(단계별 고르기)과 AI 프롬프트와 사이트 디자인 틀이 모두 이 파일을 기준으로 움직입니다.
새 팔레트 · 글꼴 · 페이지를 넣으려면 여기만 고치면 됩니다.
"""

# ① 무엇에 관한 사이트인가요? — 빠른 선택 (직접 적어도 됨)
TOPICS = ["교육 · 강의", "카페 · 음식점", "쇼핑몰 · 상품", "뷰티 · 미용", "건강 · 운동", "병원 · 상담",
          "부동산", "인테리어 · 공방", "사진 · 디자인", "여행 · 숙박", "종교 · 단체", "회사 · 브랜드",
          "유튜브 · 크리에이터", "반려동물", "행사 · 모임", "포트폴리오"]

# ② 웹사이트로 무엇을 하고 싶은가요? — 고른 목적에 따라 ④ 페이지를 추천합니다
GOALS = {
    "community": {"name": "커뮤니티 · 모임 만들기", "pages": ["about", "blog"]},
    "donation": {"name": "후원 · 기부 받기", "pages": ["about", "contact"]},
    "booking": {"name": "예약 받기", "pages": ["booking", "services"]},
    "inquiry": {"name": "문의 · 상담 받기", "pages": ["contact", "faq"]},
    "offline": {"name": "오프라인 매장 홍보", "pages": ["about", "gallery", "contact"]},
    "event": {"name": "행사 · 모임 참가자 모집", "pages": ["booking", "faq"]},
    "blog": {"name": "블로그 · 소식 올리기", "pages": ["blog"]},
    "membership": {"name": "멤버십 · 회원 모집", "pages": ["services", "faq"]},
    "products": {"name": "상품 판매", "pages": ["shop", "reviews"]},
    "services": {"name": "서비스 판매", "pages": ["services", "reviews"]},
    "portfolio": {"name": "작업물 · 전문성 소개", "pages": ["about", "gallery"]},
    "courses": {"name": "온라인 강의 판매", "pages": ["about", "courses", "contact"]},
}

# ④ 사이트에 들어갈 페이지 = 상단 메뉴(카테고리). file 은 웹 주소 뒤에 붙는 이름입니다.
# guide 는 AI에게 주는 그 페이지의 구성 안내입니다.
PAGES = {
    "home": {"name": "홈", "file": "index.html", "required": True,
             "guide": "사이트의 첫인상. 큰 첫 화면 → 소개(split) → 대표 강점(cards) → 대표 상품/강의/서비스 미리보기(list, 2~3개) → 후기(quote, 자료에 있을 때만) → 행동 유도(cta)"},
    "about": {"name": "소개", "file": "about.html",
              "guide": "누가, 왜, 어떻게. 이야기(split) → 가치 · 철학(cards 3개) → 숫자 실적(stats, 자료에 있을 때만) → 함께하는 사람(cards, 자료에 있을 때만) → cta"},
    "courses": {"name": "강의", "file": "courses.html",
                "guide": "강의 목록(list: title=강의 이름, desc=설명, meta=기간 · 대상 · 방식, price=수강료) → 수업 진행 방법(steps) → 자주 묻는 질문(faq) → cta"},
    "services": {"name": "서비스", "file": "services.html",
                 "guide": "서비스 목록(list: title, desc, meta=소요 시간 · 대상, price) → 진행 순서(steps) → 후기(quote, 자료에 있을 때만) → cta"},
    "shop": {"name": "상품", "file": "shop.html",
             "guide": "상품 목록(list: title=상품명, desc, meta=용량 · 구성, price) → 구매 안내(cards: 배송 · 교환 · 결제) → cta(구매 링크로)"},
    "gallery": {"name": "갤러리", "file": "gallery.html",
                "guide": "짧은 소개(text) → 사진 모음(gallery) → cta"},
    "blog": {"name": "소식", "file": "blog.html",
             "guide": "소식 · 글 목록(cards: title=글 제목, desc=두세 문장 요약, meta=분류) 4~6개 → 구독 · 문의 안내(cta)"},
    "reviews": {"name": "후기", "file": "reviews.html",
                "guide": "후기(quote: desc=후기 문장, title=이름 또는 이니셜, meta=구매 상품 · 수강 과정) — 자료에 있는 후기만. 없으면 '후기를 기다립니다' 안내(text) → cta"},
    "faq": {"name": "자주 묻는 질문", "file": "faq.html",
            "guide": "질문과 답(faq) 6~8개 → 더 궁금하면 문의(cta)"},
    "booking": {"name": "예약", "file": "booking.html",
                "guide": "예약 방법(steps) → 예약 가능한 항목(list: title, desc, meta=시간 · 인원, price) → 안내 · 주의 사항(cards) → cta(예약 링크로)"},
    "contact": {"name": "연락처", "file": "contact.html",
                "guide": "문의 안내(contact — 연락처 정보는 사이트가 자동으로 넣음) → 오시는 길 · 운영 시간 안내(text) → 자주 묻는 질문(faq, 3~4개)"},
}

# ③ 브랜드 성격: 레이아웃 느낌(style)이 함께 바뀝니다. 색상 · 글꼴은 성격마다 추천이 있어요.
PERSONALITIES = {
    "professional": {"name": "프로페셔널한", "desc": "단정하고 믿음직한", "tone": "신뢰감 있는 존댓말, 군더더기 없이 정확하게"},
    "playful": {"name": "장난스러운", "desc": "통통 튀고 밝은", "tone": "밝고 경쾌한 말투, 짧은 문장, 가끔 감탄사"},
    "refined": {"name": "세련된", "desc": "여백이 많고 우아한", "tone": "차분하고 품격 있는 말투, 절제된 표현"},
    "friendly": {"name": "친근한", "desc": "따뜻하고 편안한", "tone": "옆집 사람처럼 다정한 존댓말"},
    "bold": {"name": "대담한", "desc": "크고 강렬한", "tone": "짧고 힘 있는 선언형 문장"},
    "quirky": {"name": "기발한", "desc": "개성 있고 재미있는", "tone": "재치 있는 비유와 위트, 그래도 존댓말"},
    "innovative": {"name": "혁신적인", "desc": "미래적이고 기술적인", "tone": "명확하고 미래 지향적인 말투"},
}

# ⑤ 색상 팔레트: [바탕, 보조 바탕, 강조, 짙은 색, 글자색] — 밝은 것 → 어두운 것 순서
PALETTES = {
    "professional": [
        ["#F8F8F8", "#FFFFFF", "#DCDCDC", "#1C1C1C", "#000000"],
        ["#FFFFFF", "#E3E2DC", "#22A052", "#1F2420", "#000000"],
        ["#FFFFFF", "#E1E1DC", "#243250", "#282626", "#000000"],
        ["#FFFFFF", "#ECEBF0", "#8FB6DE", "#1572B6", "#000000"],
    ],
    "playful": [
        ["#FBF0F0", "#D5CDF2", "#AE9AEE", "#9A262C", "#521648"],
        ["#ECE6DE", "#EED487", "#7FB8B4", "#326699", "#2B2C26"],
        ["#FFFFFF", "#E4E8FC", "#F49AF2", "#98AEF2", "#1C2040"],
        ["#E4EAFC", "#C0E6E6", "#80E8F8", "#169A9A", "#4A2626"],
    ],
    "refined": [
        ["#F6F2EA", "#EDE3D9", "#B9A591", "#5A4C3E", "#37302A"],
        ["#FFFFFF", "#E7E4DC", "#D69883", "#4A5A56", "#323838"],
        ["#EAE7E2", "#E4E0DC", "#C0BCCA", "#7E7A44", "#5A3E22"],
        ["#F8F8F8", "#E8E8E8", "#CCCBC6", "#827A78", "#363030"],
    ],
    "friendly": [
        ["#FFF8EE", "#FFE9CC", "#F2994A", "#7A4B2A", "#3A2414"],
        ["#F4FAF4", "#DDEFD9", "#6BBF73", "#2F6B3A", "#1C2E1F"],
        ["#FFF6F4", "#FCE2DC", "#F08A7E", "#8C3B3B", "#3A1E1E"],
        ["#F5F8FF", "#DCE7FA", "#5B8DEF", "#2C4A8C", "#1A2238"],
    ],
    "bold": [
        ["#FFFFFF", "#F1F1F1", "#FF3B1F", "#111111", "#000000"],
        ["#FFF9E0", "#FFE45C", "#111111", "#2B2B2B", "#000000"],
        ["#F2F2F2", "#DADADA", "#2E3CFF", "#0D0D2B", "#000000"],
        ["#FDF0FF", "#F4C7FF", "#B100E8", "#2A0033", "#120016"],
    ],
    "quirky": [
        ["#FFFBEA", "#FFE3A3", "#FF6B6B", "#2F7D6D", "#1E2A28"],
        ["#F0FFF4", "#C7F5D6", "#7B5CFF", "#FF8A3D", "#22163F"],
        ["#FFF0F6", "#FFD1E3", "#00B3A4", "#F25C05", "#2A1A1F"],
        ["#EEF6FF", "#FFE066", "#FF4F81", "#3A86FF", "#14213D"],
    ],
    "innovative": [
        ["#F7F8FC", "#E6E9F5", "#5B5BF7", "#1A1B3A", "#0B0C1E"],
        ["#F2FBFB", "#D4F2F2", "#00B8C4", "#0F2E3A", "#061419"],
        ["#FAF7FF", "#E9DFFF", "#8A3FFC", "#24133F", "#0E0718"],
        ["#F5F5F5", "#E0E0E0", "#00C853", "#1B1F1D", "#050706"],
    ],
}

# ⑥ 글꼴 조합 (구글 무료 한글 글꼴): 제목 글꼴 + 본문 글꼴. w 는 불러올 굵기입니다.
FONT_W = {
    "Noto Sans KR": "400;500;700;900", "Noto Serif KR": "400;600;700", "IBM Plex Sans KR": "400;500;700",
    "Nanum Myeongjo": "400;700;800", "Nanum Gothic": "400;700;800", "Gowun Batang": "400;700",
    "Gowun Dodum": "", "Jua": "", "Do Hyeon": "", "Black Han Sans": "", "Sunflower": "300;500;700",
    "Gugi": "", "Yeon Sung": "", "Orbit": "", "Hahmlet": "400;600;800", "Song Myung": "",
}
FONT_PAIRS = {
    "professional": [{"head": "Noto Sans KR", "body": "Noto Sans KR"}, {"head": "IBM Plex Sans KR", "body": "Noto Sans KR"}],
    "playful": [{"head": "Jua", "body": "Gowun Dodum"}, {"head": "Do Hyeon", "body": "Nanum Gothic"}],
    "refined": [{"head": "Nanum Myeongjo", "body": "Noto Sans KR"}, {"head": "Noto Serif KR", "body": "Gowun Batang"}],
    "friendly": [{"head": "Gowun Dodum", "body": "Gowun Dodum"}, {"head": "Sunflower", "body": "Nanum Gothic"}],
    "bold": [{"head": "Black Han Sans", "body": "Noto Sans KR"}, {"head": "Do Hyeon", "body": "Noto Sans KR"}],
    "quirky": [{"head": "Gugi", "body": "Nanum Gothic"}, {"head": "Yeon Sung", "body": "Gowun Dodum"}],
    "innovative": [{"head": "Orbit", "body": "IBM Plex Sans KR"}, {"head": "Hahmlet", "body": "Noto Sans KR"}],
}

# 연락처 · 링크 칸 (사이트 아래쪽과 버튼에 들어갑니다)
CONTACT_FIELDS = {
    "phone": "전화번호", "email": "이메일", "address": "주소", "hours": "운영 시간",
    "kakao": "카카오톡 상담 링크", "apply": "신청 · 구매 · 예약 링크", "instagram": "인스타그램 주소",
    "youtube": "유튜브 주소", "blog": "블로그 주소",
}

MAX_PHOTOS = 12  # 사진 p1 ~ p12 + 로고


def font_url(pairs):
    """글꼴 이름들 → 구글 글꼴 주소"""
    fams = []
    for name in dict.fromkeys(pairs):
        w = FONT_W.get(name, "")
        fams.append("family=" + name.replace(" ", "+") + (f":wght@{w}" if w else ""))
    return "https://fonts.googleapis.com/css2?" + "&".join(fams) + "&display=swap"
