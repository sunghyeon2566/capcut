"""문구 + 디자인 틀 → 랜딩 웹페이지(HTML) · 이미지(PNG) · 썸네일.

이미지 그리기는 컴퓨터에 있는 Microsoft Edge 를 화면 없이 띄워서 합니다
(윈도우 10 · 11 에는 기본으로 있어요). 개발용으로는 LANDING_BROWSER 환경 변수에
크롬/크로미움 실행 파일 경로를 넣으면 그 브라우저를 씁니다.
"""

import json
import base64
import html
import os
import re
import zipfile
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .catalog import CATEGORIES, FONTS, LINK_SLOTS, THEMES

BASE = Path(__file__).resolve().parent.parent
env = Environment(loader=FileSystemLoader(BASE / "templates"), autoescape=select_autoescape(["html"]))


def rich(text):
    """[강조] → <em>, 줄바꿈 → <br>. 나머지는 안전하게 이스케이프."""
    safe = html.escape(text or "")
    safe = re.sub(r"\[(.+?)\]", r"<em>\1</em>", safe)
    return Markup(safe.replace("\\n", "<br>").replace("\n", "<br>"))


env.filters["rich"] = rich


def data_uri(mime, data):
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


def render_html(page, category_key, theme_key, font_key, images, info):
    """이미지로 찍을 원본 HTML. images: {slot: data_uri}"""
    theme = THEMES[theme_key]
    font = FONTS[font_key]
    families = sorted({font["display"], font["body"]})
    font_href = "https://fonts.googleapis.com/css2?" + "&".join(
        "family=" + f.replace(" ", "+") + (":wght@400;700;900" if f in ("Noto Sans KR",) else "")
        for f in families) + "&display=swap"
    return env.get_template("landing.html").render(
        page=page, cat=CATEGORIES[category_key], theme=theme, font=font, font_href=font_href,
        images=images, info=info,
    )


def _launch(p):
    path = os.environ.get("LANDING_BROWSER")
    if path:
        return p.chromium.launch(executable_path=path)
    try:
        return p.chromium.launch(channel="msedge")
    except Exception:
        return p.chromium.launch()


def _web(page, theme_key, links, info, sheets, thumb, og_image=""):
    cta = next((s for s in page["sections"] if s["type"] == "cta"), None)
    return env.get_template("web.html").render(
        page=page, theme=THEMES[theme_key], sheets=sheets, thumb=thumb, info=info, links=links,
        link_labels=LINK_SLOTS, first_link=next((links[k] for k in LINK_SLOTS if links.get(k)), ""),
        button_text=(cta or {}).get("button") or "지금 신청하기", og_image=og_image,
    )


def site_files(out_dir, url):
    """웹 링크로 올릴 파일들: index.html + img/01.png … + thumb.png (사진을 파일로 따로 두어 빨리 열리게)"""
    out = Path(out_dir)
    meta = json.loads((out / "_meta.json").read_text(encoding="utf-8"))
    files = {}
    for i, f in enumerate(meta["sheets"], 1):
        files[f"img/{i:02d}.png"] = (out / f).read_bytes()
    thumb = ""
    if meta.get("thumb") and (out / meta["thumb"]).exists():
        files["thumb.png"] = (out / meta["thumb"]).read_bytes()
        thumb = "thumb.png"
    html = _web(meta["page"], meta["theme"], meta["links"], meta["info"],
                [f"img/{i:02d}.png" for i in range(1, len(meta["sheets"]) + 1)], thumb,
                og_image=f"{url.rstrip('/')}/thumb.png" if thumb else "")
    files["index.html"] = html.encode("utf-8")
    return files


def export_all(export_html, page, category_key, theme_key, links, info, out_dir, name):
    """섹션별 PNG + 썸네일 PNG + 웹페이지 HTML 을 만들고 zip 으로 묶습니다."""
    from playwright.sync_api import sync_playwright

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "_render.html"
    tmp.write_text(export_html, encoding="utf-8")
    files, sheets, thumb = [], [], None
    with sync_playwright() as p:
        browser = _launch(p)
        view = browser.new_page(viewport={"width": 1280, "height": 1200}, device_scale_factor=1)
        view.goto(tmp.as_uri(), wait_until="networkidle")
        view.evaluate("document.fonts.ready")
        view.evaluate("window.fitAll && window.fitAll()")  # 글꼴이 다 온 뒤 썸네일 글자 크기 맞추기
        loc = view.locator(".sheet")
        for i in range(loc.count()):
            fname = f"{name}_{i + 1:02d}.png"
            data = loc.nth(i).screenshot(path=str(out / fname))
            sheets.append(data_uri("image/png", data))
            files.append(fname)
        if view.locator("#thumb").count():
            fname = f"{name}_썸네일.png"
            thumb = data_uri("image/png", view.locator("#thumb").screenshot(path=str(out / fname)))
            files.append(fname)
        browser.close()
    tmp.unlink()

    web = _web(page, theme_key, links, info, sheets, thumb)
    sheet_files = [f for f in files if not f.endswith("_썸네일.png")]
    meta_file = out / "_meta.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
    meta.update(page=page, theme=theme_key, links=links, info=info, sheets=sheet_files,
                thumb=f"{name}_썸네일.png" if thumb else "")
    meta_file.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    wname = f"{name}_웹페이지.html"
    (out / wname).write_text(web, encoding="utf-8")
    files.insert(0, wname)

    zpath = out / f"{name}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(out / f, f)
    return files, zpath.name
