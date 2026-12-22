"""사이트 내용(state) → 페이지마다 HTML.

- 미리보기: 사진 주소는 /jobs/<작업>/photo/<파일>, edit=True 면 글자를 눌러 바로 고칠 수 있게 표시
- 완성(웹 링크 · zip): 사진은 img/<파일>, 페이지는 index.html · about.html … 로 저장
"""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

from .catalog import CONTACT_FIELDS, FONT_PAIRS, PAGES, PALETTES, PERSONALITIES, font_url

_env = None


def env(template_dir):
    global _env
    if _env is None:
        _env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=select_autoescape(["html"]))
        # 줄바꿈(\n) → <br>, 문단(\n\n) → <p>
        _env.filters["br"] = lambda t: Markup("<br>").join(escape(x) for x in str(t or "").split("\n"))
        _env.filters["paras"] = lambda t: Markup("").join(
            Markup("<p>") + Markup("<br>").join(escape(x) for x in p.split("\n")) + Markup("</p>")
            for p in str(t or "").split("\n\n") if p.strip())
    return _env


def _lum(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def pick(table, ref, default_group="professional"):
    """"refined:2" 같은 선택값 → (그룹, 번호, 값)"""
    group, _, idx = (ref or "").partition(":")
    if group not in table:
        group = default_group
    items = table[group]
    i = int(idx) if idx.isdigit() and int(idx) < len(items) else 0
    return group, i, items[i]


def colors(palette_ref):
    _, _, (c1, c2, c3, c4, c5) = pick(PALETTES, palette_ref)
    accent_light = _lum(c3) > 0.32
    deep_light = _lum(c4) > 0.35
    return {
        "bg": c1, "alt": c2, "accent": c3, "deep": c4, "ink": c5,
        "onAccent": c5 if accent_light else "#FFFFFF",       # 강조색 버튼 위 글자
        "accentInk": c4 if _lum(c3) > 0.3 else c3,           # 밝은 바탕 위 강조 글자 (너무 밝으면 짙은 색으로)
        "onDeep": c5 if deep_light else "#FFFFFF",           # 짙은 띠 위 글자
        "footBg": c5, "onFoot": c1 if _lum(c1) > 0.5 else "#FFFFFF",
    }


def page_list(state):
    """메뉴 순서대로 [(key, 메뉴 이름, 파일)]"""
    names = {p["key"]: p.get("nav") or PAGES[p["key"]]["name"] for p in state["site"]["pages"] if p.get("key") in PAGES}
    return [(k, names[k], PAGES[k]["file"]) for k in names]


def contact_links(contact):
    """연락처 → 사이트에서 누를 수 있는 버튼들"""
    c = {k: str(v).strip() for k, v in (contact or {}).items() if k in CONTACT_FIELDS and str(v).strip()}
    out = []
    if c.get("phone"):
        out.append({"icon": "📞", "label": "전화", "value": c["phone"], "href": "tel:" + "".join(ch for ch in c["phone"] if ch.isdigit() or ch == "+")})
    if c.get("email"):
        out.append({"icon": "✉️", "label": "이메일", "value": c["email"], "href": "mailto:" + c["email"]})
    if c.get("kakao"):
        out.append({"icon": "💬", "label": "카카오톡 상담", "value": "채팅으로 문의하기", "href": c["kakao"]})
    if c.get("address"):
        from urllib.parse import quote
        out.append({"icon": "📍", "label": "주소", "value": c["address"], "href": "https://map.naver.com/p/search/" + quote(c["address"])})
    if c.get("hours"):
        out.append({"icon": "🕘", "label": "운영 시간", "value": c["hours"], "href": ""})
    return c, out


def render_page(state, page_key, photo_url, template_dir, edit=False, og_image=""):
    """photo_url: {"p1": "주소", "logo": "주소"}"""
    answers = state.get("answers") or {}
    site = state["site"]
    pages = page_list(state)
    page_idx = next(i for i, p in enumerate(site["pages"]) if p["key"] == page_key)
    page = site["pages"][page_idx]
    style = answers.get("personality") if answers.get("personality") in PERSONALITIES else "professional"
    _, _, fonts = pick(FONT_PAIRS, answers.get("font"), style)
    contact, contact_btns = contact_links(answers.get("contact"))
    files = {k: f for k, _, f in pages}
    # 버튼이 갈 곳: 신청 링크 → 카카오톡 → 연락처 페이지 → 첫 페이지
    target = contact.get("apply") or contact.get("kakao") or files.get("contact") or files.get("booking") or "index.html"
    photos = [u for k, u in photo_url.items() if k != "logo"]
    return env(template_dir).get_template("site.html").render(
        site=site["site"], page=page, page_idx=page_idx, pages=pages, current=page_key, style=style,
        c=colors(answers.get("palette") or style + ":0"), fonts=fonts, font_href=font_url([fonts["head"], fonts["body"]]),
        photo=photo_url, photos=photos, logo=photo_url.get("logo", ""), contact=contact, contact_btns=contact_btns,
        target=target, ext=lambda u: u.startswith("http"), edit=edit, og_image=og_image, is_home=page_key == "home",
    )


def photo_files(folder):
    folder = Path(folder)
    if not folder.exists():
        return {}
    order = lambda f: (f.stem == "logo", int(f.stem[1:]) if f.stem[1:].isdigit() else 99)
    return {f.stem: f for f in sorted(folder.iterdir(), key=order) if f.is_file()}


def site_files(state, photo_folder, template_dir, url=""):
    """완성 사이트 파일 {경로: bytes} — 웹 링크(Cloudflare)와 zip 받기에 같이 씁니다."""
    pf = photo_files(photo_folder)
    photo_url = {k: f"img/{f.name}" for k, f in pf.items()}
    out = {f"img/{f.name}": f.read_bytes() for f in pf.values()}
    home = next((p for p in state["site"]["pages"] if p["key"] == "home"), state["site"]["pages"][0])
    og = home["hero"].get("image")
    og_image = f"{url.rstrip('/')}/{photo_url[og]}" if url and og in photo_url else ""
    for key, _, fname in page_list(state):
        out[fname] = render_page(state, key, photo_url, template_dir, og_image=og_image).encode("utf-8")
    return out
