"""메인 화면에 떠 있는 예시 카드 이미지를 만듭니다 (static/samples/*.png).

외부 사진 없이 우리 디자인 틀로만 그립니다. 디자인 틀을 바꾼 뒤 한 번 다시 실행하세요.
    python tools/make_samples.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from core.copywriter import write_sample  # noqa: E402
from core.render import _launch, render_html  # noqa: E402

SAMPLES = {
    "lecture": ("왕초보 유튜브 수익화 4주 과정", "4주 만에 첫 수익까지 함께해요", ["pop", "trust"]),
    "free_class": ("스마트폰 사진 무료 특강", "1시간이면 인생 사진 완성", ["neon", "pop"]),
    "product": ("저당 수제 그래놀라", "아침 한 그릇, 속이 편해요", ["warm", "clean"]),
    "company": ("한빛 인테리어", "20년 경력, 집을 새로 짓듯 고칩니다", ["trust", "premium"]),
    "store": ("동네 수제버거", "패티를 매일 아침 직접 빚어요", ["warm", "pop"]),
    "service": ("세무 기장 대행 서비스", "사장님은 장사만, 세금은 저희가", ["neon", "clean"]),
    "event": ("30일 걷기 챌린지", "매일 30분, 함께 걸어요", ["pop", "neon"]),
    "seminar": ("2027 부동산 트렌드 세미나", "현업 전문가 5인의 인사이트", ["premium", "trust"]),
}


def main():
    out = ROOT / "static" / "samples"
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = _launch(p)
        page = browser.new_page(viewport={"width": 1200, "height": 1500})
        for key, (subject, tagline, themes) in SAMPLES.items():
            for theme in themes:
                info = {"subject": subject, "tagline": tagline}
                content = write_sample(key, info, set())
                content["sections"] = content["sections"][:1]
                page.set_content(render_html(content, key, theme, "bold", {}, info), wait_until="networkidle")
                page.evaluate("document.fonts.ready")
                page.locator(".sheet").first.screenshot(path=str(out / f"{key}_{theme}.png"))
                print("made", key, theme)
        browser.close()


if __name__ == "__main__":
    main()
