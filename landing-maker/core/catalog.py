"""랜딩 종류(카테고리) · 느낌과 색상(테마) · 사진 칸 정의.

화면과 AI 프롬프트와 디자인 틀이 모두 이 파일을 기준으로 움직입니다.
새 카테고리나 색상을 추가하려면 여기만 고치면 됩니다.
"""

# 섹션 종류: 렌더러(templates/landing.html)가 이 이름으로 모양을 고릅니다.
SECTION_TYPES = [
    "hero",      # 첫 화면: 큰 제목 + 대표 사진
    "worry",     # 걱정·문제: 말풍선
    "answer",    # 해답: 동그라미 강조 + 단계 아이콘
    "features",  # 번호 카드: 배우는 것 · 특징 · 서비스
    "compare",   # 이전 vs 이후 비교
    "proof",     # 실적 · 후기: 큰 숫자 카드 + 사진
    "audience",  # 이런 분께: 체크 목록
    "offer",     # 혜택 · 가격 · 선물
    "cta",       # 마무리: 행동 버튼
]

# 각 카테고리: 이름, 아이콘, 버튼 색, 설명, 섹션 순서(기·승·전·결), 입력 칸 안내
CATEGORIES = {
    "lecture": {
        "name": "강의 소개", "icon": "🎓", "glow": "#a855f7",
        "desc": "온라인 · 오프라인 강의 모집",
        "sections": ["hero", "worry", "answer", "features", "proof", "audience", "offer", "cta"],
        "examples": {"subject": "예) 왕초보 유튜브 수익화 4주 과정", "tagline": "예) 4주 만에 첫 수익까지 함께해요"},
        "labels": {"subject": "강의 이름", "features": "커리큘럼 · 배우는 것", "offer": "수강 혜택 · 수강료"},
    },
    "free_class": {
        "name": "무료 특강", "icon": "🎤", "glow": "#ff3ec8",
        "desc": "무료 특강 · 설명회 홍보",
        "sections": ["hero", "worry", "answer", "features", "proof", "audience", "offer", "cta"],
        "examples": {"subject": "예) 스마트폰 사진 잘 찍는 법 무료 특강", "tagline": "예) 1시간이면 인생 사진 완성"},
        "labels": {"subject": "특강 제목", "features": "특강에서 배우는 것", "offer": "참여자 선물"},
    },
    "product": {
        "name": "상품 판매", "icon": "🛍️", "glow": "#22c55e",
        "desc": "상품 상세페이지 · 판매",
        "sections": ["hero", "worry", "answer", "features", "compare", "proof", "offer", "cta"],
        "examples": {"subject": "예) 저당 수제 그래놀라", "tagline": "예) 아침 한 그릇, 속이 편해요"},
        "labels": {"subject": "상품 이름", "features": "상품 특징", "offer": "가격 · 구매 혜택"},
    },
    "company": {
        "name": "회사 소개", "icon": "🏢", "glow": "#38bdf8",
        "desc": "회사 · 브랜드 소개",
        "sections": ["hero", "worry", "answer", "features", "proof", "audience", "cta"],
        "examples": {"subject": "예) 한빛 인테리어", "tagline": "예) 20년 경력, 집을 새로 짓듯 고칩니다"},
        "labels": {"subject": "회사 이름", "features": "주요 서비스 · 강점", "offer": "제안 · 문의 혜택"},
    },
    "store": {
        "name": "가게 홍보", "icon": "🏪", "glow": "#f59e0b",
        "desc": "음식점 · 카페 · 미용실 · 학원",
        "sections": ["hero", "features", "proof", "audience", "offer", "cta"],
        "examples": {"subject": "예) 동네 수제버거 '버거하우스'", "tagline": "예) 패티를 매일 아침 직접 빚어요"},
        "labels": {"subject": "가게 이름", "features": "대표 메뉴 · 자랑거리", "offer": "이벤트 · 쿠폰"},
    },
    "service": {
        "name": "서비스 소개", "icon": "🧩", "glow": "#14b8a6",
        "desc": "앱 · 프로그램 · 대행 서비스",
        "sections": ["hero", "worry", "answer", "features", "compare", "proof", "offer", "cta"],
        "examples": {"subject": "예) 세무 기장 대행 서비스", "tagline": "예) 사장님은 장사만, 세금은 저희가"},
        "labels": {"subject": "서비스 이름", "features": "주요 기능", "offer": "요금 · 혜택"},
    },
    "event": {
        "name": "이벤트 · 모집", "icon": "🎉", "glow": "#f43f5e",
        "desc": "챌린지 · 체험단 · 회원 모집",
        "sections": ["hero", "worry", "features", "offer", "audience", "cta"],
        "examples": {"subject": "예) 30일 걷기 챌린지", "tagline": "예) 매일 30분, 함께 걸어요"},
        "labels": {"subject": "이벤트 이름", "features": "참여 방법 · 진행 내용", "offer": "참여 혜택 · 상품"},
    },
    "seminar": {
        "name": "행사 · 세미나", "icon": "📅", "glow": "#6366f1",
        "desc": "행사 · 세미나 · 박람회",
        "sections": ["hero", "worry", "features", "proof", "audience", "offer", "cta"],
        "examples": {"subject": "예) 2027 부동산 트렌드 세미나", "tagline": "예) 현업 전문가 5인의 인사이트"},
        "labels": {"subject": "행사 이름", "features": "행사 프로그램", "offer": "참가 혜택 · 참가비"},
    },
}

# 느낌과 색상. css 값은 templates/landing.html 의 CSS 변수로 들어갑니다.
THEMES = {
    "pop": {
        "name": "강렬한 팝", "desc": "연두 · 빨강, 눈에 확 띄는 홍보형",
        "css": {"bg1": "#C6EE5B", "bg2": "#A9DC3C", "paper": "#FFFFFF", "soft": "#FFF6E8",
                "ink": "#151515", "muted": "#5B5B5B", "accent": "#E8312F", "accent2": "#B51F1D",
                "dark": "#4A0E10", "onDark": "#FFFFFF", "hl": "#FFD23F"},
    },
    "trust": {
        "name": "믿음직한 블루", "desc": "남색 · 파랑, 강의 · 회사 소개에 잘 어울림",
        "css": {"bg1": "#EEF3FB", "bg2": "#DCE6F5", "paper": "#FFFFFF", "soft": "#F4F7FC",
                "ink": "#14223F", "muted": "#4B5E80", "accent": "#1E63E6", "accent2": "#1546A8",
                "dark": "#0F1D3A", "onDark": "#FFFFFF", "hl": "#FFD23F"},
    },
    "neon": {
        "name": "네온 다크", "desc": "검정 · 핑크 · 보라, 트렌디한 AI · 콘텐츠 느낌",
        "css": {"bg1": "#0B0A12", "bg2": "#16112A", "paper": "#1C1730", "soft": "#120F20",
                "ink": "#FFFFFF", "muted": "#B9B3D6", "accent": "#FF3EC8", "accent2": "#9B3DFF",
                "dark": "#05040A", "onDark": "#FFFFFF", "hl": "#3EE6FF"},
    },
    "premium": {
        "name": "프리미엄 블랙골드", "desc": "검정 · 금색, 고급 상품 · 컨설팅",
        "css": {"bg1": "#121212", "bg2": "#1C1A16", "paper": "#1F1D18", "soft": "#17150F",
                "ink": "#F6EFDF", "muted": "#C9BFA8", "accent": "#D8B45A", "accent2": "#A8873A",
                "dark": "#0A0A0A", "onDark": "#F6EFDF", "hl": "#F3D27A"},
    },
    "warm": {
        "name": "따뜻한 크림", "desc": "크림 · 주황, 가게 · 생활 · 시니어 친화",
        "css": {"bg1": "#FFF3E2", "bg2": "#FFE6C7", "paper": "#FFFFFF", "soft": "#FFF9F1",
                "ink": "#3A2414", "muted": "#7A5A44", "accent": "#F2711C", "accent2": "#C4560E",
                "dark": "#5A2E12", "onDark": "#FFFFFF", "hl": "#FFD23F"},
    },
    "clean": {
        "name": "깔끔한 민트", "desc": "흰색 · 민트, 병원 · 교육 · 서비스",
        "css": {"bg1": "#F2FBF8", "bg2": "#DDF5EC", "paper": "#FFFFFF", "soft": "#F7FCFA",
                "ink": "#11302A", "muted": "#4E6B64", "accent": "#12B886", "accent2": "#0B8A64",
                "dark": "#0F3D33", "onDark": "#FFFFFF", "hl": "#FFE066"},
    },
}

# 글꼴 느낌
FONTS = {
    "bold": {"name": "굵고 힘 있게", "display": "Black Han Sans", "body": "Noto Sans KR"},
    "round": {"name": "둥글고 친근하게", "display": "Jua", "body": "Gowun Dodum"},
    "elegant": {"name": "우아하고 고급스럽게", "display": "Nanum Myeongjo", "body": "Noto Sans KR"},
}

# 사진 칸: 화면에서 올리는 칸 이름 = 섹션의 image 값
IMAGE_SLOTS = {
    "main": "대표 사진 (첫 화면)",
    "person": "인물 사진 (강사 · 대표 · 직원)",
    "product": "상품 · 서비스 화면 사진",
    "place": "현장 · 매장 · 강의 사진",
    "review": "후기 · 리뷰 캡처",
    "logo": "로고",
}

# 링크 칸: 버튼으로 들어갈 링크
LINK_SLOTS = {
    "apply": "신청 · 구매 링크",
    "chat": "카카오톡 · 문의 링크",
    "meeting": "줌 · 온라인 참여 링크",
    "site": "홈페이지 · 스토어 링크",
}
