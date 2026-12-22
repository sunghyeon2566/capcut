"""랜딩제작기 — 더블클릭하면 인터넷 창으로 제작 화면이 열리는 프로그램.

흐름: 랜딩 종류 고르기 → 느낌 · 색상 고르기 → 자료 넣기 → AI 문구(또는 예시 문구)
      → 고치기 · 미리보기 → 이미지 · 썸네일 · 웹페이지 받기
"""

import json
import os
import re
import socket
import sys
import threading
import time
import urllib.request
import uuid
import webbrowser
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

from core.catalog import CATEGORIES, FONTS, IMAGE_SLOTS, LINK_SLOTS, THEMES
from core.copywriter import write_quick, write_sample, write_with_claude
from core import publish
from core.render import data_uri, export_all, render_html, site_files
from license import License

# exe 로 묶였을 때는 exe 옆 폴더에 작업파일 · 설정을 둡니다.
APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
RES_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
JOBS = APP_DIR / "작업파일"
CONFIG = APP_DIR / "설정.json"
PORT = int(os.environ.get("LANDING_PORT", "5070"))

app = Flask(__name__, template_folder=str(RES_DIR / "templates"), static_folder=str(RES_DIR / "static"))
app.config["MAX_CONTENT_LENGTH"] = 80 * 1024 * 1024
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0  # 새 판을 받으면 예전 화면 파일이 남지 않게
app.json.sort_keys = False  # 카테고리 · 사진 칸 순서를 정의한 순서 그대로 유지
app.jinja_env.policies["json.dumps_kwargs"] = {"sort_keys": False}
IMG_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}
LICENSE = License("landing-maker", str(APP_DIR))  # 강사님 인증키 발급기에서는 '랜딩제작기'


@app.before_request
def need_license():
    """인증 전에는 첫 화면과 인증 기능만 쓸 수 있어요 (인증키는 강사님 발급기에서 컴퓨터마다 만든다)"""
    if request.path in ("/", "/api/license", "/api/version", "/api/shutdown", "/favicon.ico") or request.path.startswith("/static/") or LICENSE.ok:
        return None
    return jsonify(error=LICENSE.error or "먼저 수강생 인증을 해 주세요.", license=True), 403


@app.get("/api/version")
def version():
    return jsonify(app="랜딩제작기", version=2)


@app.post("/api/shutdown")
def shutdown():
    """새 판을 켰을 때 예전 판을 끄는 데 쓴다. 다른 웹페이지가 부르지 못하게 전용 머리말이 있어야 한다."""
    if request.headers.get("X-Landing-Shutdown") != "1":
        abort(403)
    threading.Timer(0.4, lambda: os._exit(0)).start()
    return jsonify(ok=True)


@app.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/api/license")
def license_status():
    return jsonify(LICENSE.status())


@app.post("/api/license")
def license_activate():
    try:
        LICENSE.activate((request.get_json(silent=True) or {}).get("key", ""))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(LICENSE.status())


def load_config():
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def job_dir(job):
    if not re.fullmatch(r"[0-9a-f]{12}", job or ""):
        abort(400)
    return JOBS / job


def job_images(job):
    """작업 폴더에 저장된 사진 칸 → data URI"""
    folder = job_dir(job) / "사진"
    images = {}
    if folder.exists():
        for f in folder.iterdir():
            mime = "image/png" if f.suffix == ".png" else "image/webp" if f.suffix == ".webp" else "image/jpeg"
            images[f.stem] = data_uri(mime, f.read_bytes())
    return images


@app.get("/")
def home():
    catalog = {"categories": CATEGORIES, "themes": THEMES, "fonts": FONTS,
               "imageSlots": IMAGE_SLOTS, "linkSlots": LINK_SLOTS}
    samples = sorted(p.name for p in (RES_DIR / "static" / "samples").glob("*.jpg"))
    ver = int(max((RES_DIR / "static" / n).stat().st_mtime for n in ("app.js", "app.css")))
    return render_template("index.html", catalog=catalog, samples=samples, ver=ver)


USD_KRW = 1450  # 비용 안내용 환율 (실제 청구는 달러, Claude 콘솔에서 확인)


def add_cost(usd):
    """이번 AI 사용 비용을 누적하고, 화면에 보여 줄 값을 돌려줍니다."""
    cfg = load_config()
    cfg["total_usd"] = round(cfg.get("total_usd", 0) + usd, 4)
    save_config(cfg)
    return {"usd": usd, "krw": round(usd * USD_KRW), "totalUsd": cfg["total_usd"],
            "totalKrw": round(cfg["total_usd"] * USD_KRW)}


@app.get("/api/config")
def get_config():
    cfg = load_config()
    total = cfg.get("total_usd", 0)
    return jsonify(hasKey=bool(cfg.get("api_key")), hasWeb=bool(cfg.get("cf_token") and cfg.get("cf_account")), webAccount=cfg.get("cf_account_name", ""),
                   totalUsd=total, totalKrw=round(total * USD_KRW))


@app.post("/api/cloudflare")
def set_cloudflare():
    """웹 링크용 Cloudflare 열쇠(API 토큰) 저장 (이 컴퓨터의 설정.json 에만). 계정은 열쇠로 자동으로 찾아요."""
    body = request.json or {}
    token = "".join((body.get("token") or "").split())
    account = "".join((body.get("account") or "").split()).lower()
    cfg = load_config()
    if not token:  # 비우고 저장하면 지우기
        for k in ("cf_token", "cf_account", "cf_account_name"):
            cfg.pop(k, None)
        save_config(cfg)
        return jsonify(ok=True, account="")
    if len(token) < 30:
        return jsonify(ok=False, error="열쇠가 너무 짧아요. Cloudflare 에서 만든 열쇠(API 토큰)를 빠짐없이 복사해 주세요."), 400
    if account and not re.fullmatch(r"[0-9a-f]{32}", account):
        return jsonify(ok=False, error="계정 ID 는 영어 · 숫자 32자리예요. 다시 복사해 주세요."), 400
    try:
        if account:
            publish.check_account(token, account)
            name = account[:8] + "…"
        else:
            account, name = publish.find_account(token)
    except publish.PublishError as e:
        return jsonify(ok=False, error=str(e), need_account=not account), 400
    cfg.update(cf_token=token, cf_account=account, cf_account_name=name)
    save_config(cfg)
    return jsonify(ok=True, account=name)


@app.post("/api/publish")
def publish_web():
    """받기에서 만든 이미지로 웹 링크 만들기. 같은 작업은 같은 주소로 새로 올린다."""
    body = request.json or {}
    out = job_dir(body.get("job")) / "out"
    meta_file = out / "_meta.json"
    if not meta_file.exists():
        return jsonify(ok=False, error="먼저 [🖼️ 만들기 시작]으로 이미지를 만들어 주세요."), 400
    cfg = load_config()
    token, account = cfg.get("cf_token"), cfg.get("cf_account")
    if not (token and account):
        return jsonify(ok=False, error="먼저 🌐 웹 링크 설정(Cloudflare 열쇠)을 해 주세요.", need_token=True), 400
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    if isinstance(body.get("links"), dict):  # [링크 고치기]로 바꾼 링크는 이미지를 다시 안 만들어도 반영
        meta["links"] = {k: str(v).strip() for k, v in body["links"].items() if k in LINK_SLOTS and str(v).strip()}
        meta_file.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    try:
        project, url = publish.ensure_project(token, account, meta.get("cf_project"), body.get("slug") or "", "landing")
        meta.pop("site_id", None)  # 예전 웹 링크(사이트 번호)는 더 안 써요
        meta.update(cf_project=project, url=url)
        meta_file.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        publish.deploy(token, account, project, site_files(out, url))
    except publish.PublishError as e:
        return jsonify(ok=False, error=str(e)), 500
    except Exception as e:
        return jsonify(ok=False, error=f"웹 링크를 만들지 못했어요: {e}"), 500
    return jsonify(ok=True, url=url)


@app.post("/api/config")
def set_config():
    key = (request.json or {}).get("api_key", "").strip()
    if key and not key.startswith("sk-ant-"):
        return jsonify(ok=False, error="키는 sk-ant- 로 시작해요. 다시 복사해 주세요."), 400
    cfg = load_config()
    cfg["api_key"] = key
    save_config(cfg)
    return jsonify(ok=True)


@app.post("/api/write")
def write():
    form = request.form
    category = form.get("category")
    if category not in CATEGORIES:
        abort(400)
    info = json.loads(form.get("info") or "{}")
    job = form.get("job") or uuid.uuid4().hex[:12]
    folder = job_dir(job)
    (folder / "사진").mkdir(parents=True, exist_ok=True)

    images, docs = [], []
    for slot in IMAGE_SLOTS:
        f = request.files.get(f"img_{slot}")
        if f and f.mimetype in IMG_TYPES:
            data = f.read()
            ext = {"image/png": ".png", "image/webp": ".webp"}.get(f.mimetype, ".jpg")
            for old in (folder / "사진").glob(f"{slot}.*"):
                old.unlink()
            (folder / "사진" / f"{slot}{ext}").write_bytes(data)
            images.append((slot, f.mimetype, data))
    for f in request.files.getlist("docs"):
        if f.filename:
            mime = "application/pdf" if f.filename.lower().endswith(".pdf") else "text/plain"
            docs.append((f.filename, mime, f.read()))
    # 이번에 새로 올리지 않은 사진 칸도 이전에 올린 것이 있으면 씁니다.
    have = {s for s, _, _ in images} | set(job_images(job))

    try:
        if form.get("mode") == "ai":
            key = load_config().get("api_key")
            if not key:
                return jsonify(ok=False, error="먼저 오른쪽 위 🔑 내 API 키를 넣어 주세요."), 400
            # 다시 쓸 때는 저장된 사진도 AI가 보도록 함께 보냅니다.
            if not images:
                for f in (folder / "사진").iterdir():
                    mime = "image/png" if f.suffix == ".png" else "image/webp" if f.suffix == ".webp" else "image/jpeg"
                    images.append((f.stem, mime, f.read_bytes()))
            page, usd = write_with_claude(key, category, info, images, docs)
            return jsonify(ok=True, job=job, page=page, cost=add_cost(usd))
        page = write_sample(category, info, have)
    except Exception as e:  # 화면에 쉬운 말로 보여 줍니다.
        return jsonify(ok=False, error=friendly(e)), 500
    return jsonify(ok=True, job=job, page=page)


QUICK_SLOTS = ["main", "product", "place", "review"]


@app.post("/api/quick")
def quick():
    """사진 한 장(최대 4장)으로 랜딩 종류 · 문구까지 자동 완성"""
    sample = request.form.get("mode") == "sample"  # 무료 미리보기 (예시 문구, AI 안 씀)
    category = request.form.get("category") or None
    if category and category not in CATEGORIES:
        abort(400)
    key = load_config().get("api_key")
    if not key and not sample:
        return jsonify(ok=False, error="먼저 오른쪽 위 🔑 내 API 키를 넣어 주세요."), 400
    files = [f for f in request.files.getlist("photos") if f.mimetype in IMG_TYPES][:4]
    if not files:
        return jsonify(ok=False, error="사진을 한 장 이상 넣어 주세요."), 400
    job = uuid.uuid4().hex[:12]
    folder = job_dir(job) / "사진"
    folder.mkdir(parents=True, exist_ok=True)
    images = []
    for slot, f in zip(QUICK_SLOTS, files):
        data = f.read()
        ext = {"image/png": ".png", "image/webp": ".webp"}.get(f.mimetype, ".jpg")
        (folder / f"{slot}{ext}").write_bytes(data)
        images.append((slot, f.mimetype, data))
    memo = (request.form.get("memo") or "").strip()
    if sample:
        cat = category or "product"
        subject = re.split(r"[,·/]", memo)[0].strip() if memo else ""
        page = write_sample(cat, {"subject": subject}, {s for s, _, _ in images})
        page.update(category=cat, subject=subject or CATEGORIES[cat]["name"], tagline="")
        return jsonify(ok=True, job=job, page=page, cost=None, sample=True)
    try:
        page, usd = write_quick(key, images, memo, category)
    except Exception as e:
        return jsonify(ok=False, error=friendly(e)), 500
    return jsonify(ok=True, job=job, page=page, cost=add_cost(usd))


def friendly(e):
    import anthropic
    if isinstance(e, anthropic.AuthenticationError):
        return "API 키가 올바르지 않아요. 🔑 내 API 키에 다시 넣어 주세요."
    if isinstance(e, anthropic.PermissionDeniedError):
        return "이 키로는 쓸 수 없어요. Claude 콘솔에서 키 권한을 확인해 주세요."
    if isinstance(e, anthropic.RateLimitError):
        return "잠시 사용량이 많아요. 1분 뒤에 다시 해 주세요."
    if isinstance(e, anthropic.BadRequestError) and "credit" in str(e).lower():
        return "크레딧이 부족해요. console.anthropic.com → Billing 에서 충전해 주세요."
    if isinstance(e, anthropic.APIConnectionError):
        return "인터넷 연결을 확인해 주세요."
    return f"문제가 생겼어요: {e}"


@app.post("/api/preview")
def preview():
    body = request.json or {}
    html = render_html(body["page"], body["category"], body["theme"], body["font"],
                       job_images(body["job"]), body.get("info") or {})
    return html


@app.post("/api/export")
def export():
    body = request.json or {}
    job = body["job"]
    name = re.sub(r'[\\/:*?"<>|\s]+', "_", (body.get("name") or "랜딩").strip())[:40] or "랜딩"
    html = render_html(body["page"], body["category"], body["theme"], body["font"],
                       job_images(job), body.get("info") or {})
    try:
        files, zipname = export_all(html, body["page"], body["category"], body["theme"],
                                    body.get("links") or {}, body.get("info") or {},
                                    job_dir(job) / "out", name)
    except Exception as e:
        return jsonify(ok=False, error=f"이미지를 그리지 못했어요. Microsoft Edge 가 설치되어 있는지 확인해 주세요. ({e})"), 500
    return jsonify(ok=True, files=files, zip=zipname, folder=str(job_dir(job) / "out"))


# ── 하던 작업: 작업 폴더마다 작업.json 에 화면 상태를 저장해 두고, 최근 10개를 다시 연다 ──
RECENT = 10


def job_state_file(job):
    return job_dir(job) / "작업.json"


@app.post("/api/job/save")
def job_save():
    body = request.json or {}
    job = body.get("job")
    if not job or not job_dir(job).exists():
        return jsonify(ok=False), 400
    keep = {k: body.get(k) for k in ("category", "theme", "font", "page", "info", "links", "name", "slug")}
    if keep["category"] not in CATEGORIES:
        return jsonify(ok=False), 400
    keep["updated"] = time.time()
    job_state_file(job).write_text(json.dumps(keep, ensure_ascii=False), encoding="utf-8")
    return jsonify(ok=True)


def job_card(folder):
    st = json.loads((folder / "작업.json").read_text(encoding="utf-8"))
    job, out = folder.name, folder / "out"
    meta = {}
    if (out / "_meta.json").exists():
        try:
            meta = json.loads((out / "_meta.json").read_text(encoding="utf-8"))
        except ValueError:
            pass
    thumb = ""
    if meta.get("thumb") and (out / meta["thumb"]).exists():
        thumb = f"/jobs/{job}/{meta['thumb']}"
    else:
        photos = sorted((folder / "사진").glob("*"), key=lambda f: (f.stem != "main", f.stem)) if (folder / "사진").exists() else []
        if photos:
            thumb = f"/jobs/{job}/photo/{photos[0].name}"
    info, page = st.get("info") or {}, st.get("page") or {}
    cat = CATEGORIES.get(st["category"], {})
    return {"job": job, "title": page.get("page_title") or info.get("subject") or cat.get("name", ""),
            "icon": cat.get("icon", ""), "category": f"{cat.get('icon', '')} {cat.get('name', '')}", "updated": st.get("updated", 0),
            "thumb": thumb, "url": meta.get("url", ""), "exported": bool(meta.get("sheets"))}


@app.get("/api/jobs")
def jobs_list():
    cards = []
    if JOBS.exists():
        for f in JOBS.iterdir():
            if (f / "작업.json").exists():
                try:
                    cards.append(job_card(f))
                except (ValueError, KeyError, OSError):
                    pass
    cards.sort(key=lambda c: c["updated"], reverse=True)
    return jsonify(jobs=cards[:RECENT])


@app.get("/api/job/<job>")
def job_load(job):
    f = job_state_file(job)
    if not f.exists():
        return jsonify(ok=False, error="작업을 찾지 못했어요."), 404
    st = json.loads(f.read_text(encoding="utf-8"))
    folder = job_dir(job) / "사진"
    st["photos"] = {p.stem: f"/jobs/{job}/photo/{p.name}" for p in folder.glob("*")} if folder.exists() else {}
    meta_file = job_dir(job) / "out" / "_meta.json"
    st["url"] = json.loads(meta_file.read_text(encoding="utf-8")).get("url", "") if meta_file.exists() else ""
    return jsonify(ok=True, job=job, **st)


@app.post("/api/job/<job>/delete")
def job_delete(job):
    import shutil
    folder = job_dir(job)  # 12자리 작업 번호만 통과 (다른 폴더는 지울 수 없음)
    if folder.exists() and folder.parent == JOBS:
        shutil.rmtree(folder)
    return jsonify(ok=True)


@app.get("/jobs/<job>/photo/<name>")
def job_photo(job, name):
    return send_from_directory(job_dir(job) / "사진", name)


@app.get("/jobs/<job>/<path:name>")
def download(job, name):
    return send_from_directory(job_dir(job) / "out", name, as_attachment=request.args.get("dl") == "1")


@app.post("/api/open-folder")
def open_folder():
    path = job_dir((request.json or {}).get("job")) / "out"
    if hasattr(os, "startfile") and path.exists():
        os.startfile(path)  # 윈도우: 탐색기로 열기
        return jsonify(ok=True)
    return jsonify(ok=False, folder=str(path))


def port_free(port):
    with socket.socket() as s:
        if os.name != "nt":  # 리눅스·맥: 방금 꺼진 자리(TIME_WAIT)는 빈 것으로 (윈도우에서는 이 설정이 남의 자리를 뺏으므로 쓰지 않음)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def pick_port():
    """이미 켜진 랜딩제작기가 있으면 끄고, 그래도 막혀 있으면 (예전 판 · 다른 프로그램) 빈 번호를 찾는다"""
    if port_free(PORT):
        return PORT
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/shutdown", data=b"{}", method="POST",
                                     headers={"X-Landing-Shutdown": "1", "Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=2).read()
        for _ in range(20):
            time.sleep(0.25)
            if port_free(PORT):
                return PORT
    except Exception:
        pass
    print("  ※ 예전에 켜 둔 랜딩제작기가 아직 켜져 있어요. 작업표시줄의 예전 검은 창은 닫아 주세요.")
    return next(p for p in range(PORT + 1, PORT + 50) if port_free(p))


def main():
    JOBS.mkdir(parents=True, exist_ok=True)
    port = pick_port()
    url = f"http://127.0.0.1:{port}"
    print("=" * 50)
    print("  랜딩제작기가 켜졌어요.")
    print(f"  인터넷 창이 안 열리면 주소창에 {url}")
    print("  이 검은 창을 닫으면 프로그램이 꺼져요.")
    print("=" * 50)
    if not os.environ.get("LANDING_NO_BROWSER"):
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
