"""웹사이트제작기 — 더블클릭하면 인터넷 창으로 제작 화면이 열리는 프로그램.

흐름: ① 주제 → ② 목적 → ③ 사이트 제목 · 브랜드 성격 → ④ 페이지(상단 메뉴) → ⑤ 색상 팔레트 → ⑥ 글꼴
      → ⑦ 자료 · 사진 · 연락처 → AI 문구(또는 무료 예시 문구) → ⑧ 미리보기에서 글자 눌러 고치기 → ⑨ 웹 링크 · zip
"""

import io
import json
import os
import re
import shutil
import socket
import sys
import threading
import time
import urllib.request
import uuid
import webbrowser
import zipfile
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_file, send_from_directory

from core import publish
from core.catalog import (CONTACT_FIELDS, FONT_PAIRS, GOALS, MAX_PHOTOS, PAGES, PALETTES, PERSONALITIES,
                          TOPICS, font_url)
from core.render import page_list, photo_files, render_page, site_files
from core.writer import USD_KRW, write_sample, write_with_claude
from license import License

APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
RES_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
TEMPLATES = RES_DIR / "templates"
JOBS = APP_DIR / "작업파일"
CONFIG = APP_DIR / "설정.json"
PORT = int(os.environ.get("SITE_PORT", "5080"))
RECENT = 10

app = Flask(__name__, template_folder=str(TEMPLATES), static_folder=str(RES_DIR / "static"))
app.config["MAX_CONTENT_LENGTH"] = 60 * 1024 * 1024
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
app.json.sort_keys = False
app.jinja_env.policies["json.dumps_kwargs"] = {"sort_keys": False}
IMG_EXT = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif"}
LICENSE = License("site-maker", str(APP_DIR))  # 강사님 인증키 발급기에서는 '웹사이트제작기'


@app.before_request
def need_license():
    """인증 전에는 첫 화면과 인증 기능만 쓸 수 있어요"""
    if request.path in ("/", "/api/license", "/api/version", "/api/shutdown", "/favicon.ico") \
            or request.path.startswith("/static/") or LICENSE.ok:
        return None
    return jsonify(error=LICENSE.error or "먼저 수강생 인증을 해 주세요.", license=True), 403


@app.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/api/version")
def version():
    return jsonify(app="웹사이트제작기", version=1)


@app.post("/api/shutdown")
def shutdown():
    """새 판을 켰을 때 예전 판을 끄는 데 쓴다 (전용 머리말이 있어야 함)"""
    if request.headers.get("X-Site-Shutdown") != "1":
        abort(403)
    threading.Timer(0.4, lambda: os._exit(0)).start()
    return jsonify(ok=True)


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


# ── 설정 (API 키 · Cloudflare 열쇠 · 누적 비용) ──
def load_config():
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def add_cost(usd):
    cfg = load_config()
    cfg["total_usd"] = round(cfg.get("total_usd", 0) + usd, 4)
    save_config(cfg)
    return {"usd": usd, "krw": round(usd * USD_KRW), "totalUsd": cfg["total_usd"], "totalKrw": round(cfg["total_usd"] * USD_KRW)}


@app.get("/api/config")
def get_config():
    cfg = load_config()
    total = cfg.get("total_usd", 0)
    return jsonify(hasKey=bool(cfg.get("api_key")), hasWeb=bool(cfg.get("cf_token") and cfg.get("cf_account")), webAccount=cfg.get("cf_account_name", ""),
                   totalUsd=total, totalKrw=round(total * USD_KRW))


@app.post("/api/config")
def set_config():
    key = (request.json or {}).get("api_key", "").strip()
    if key and not key.startswith("sk-ant-"):
        return jsonify(ok=False, error="키는 sk-ant- 로 시작해요. 다시 복사해 주세요."), 400
    cfg = load_config()
    cfg["api_key"] = key
    save_config(cfg)
    return jsonify(ok=True)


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


@app.get("/")
def home():
    catalog = {"topics": TOPICS, "goals": GOALS, "pages": {k: {"name": v["name"], "required": v.get("required", False)} for k, v in PAGES.items()},
               "personalities": PERSONALITIES, "palettes": PALETTES, "fontPairs": FONT_PAIRS,
               "fontHref": font_url([f for g in FONT_PAIRS.values() for p in g for f in (p["head"], p["body"])]),
               "contact": CONTACT_FIELDS, "maxPhotos": MAX_PHOTOS}
    samples = sorted(p.name for p in (RES_DIR / "static" / "samples").glob("*.jpg"))
    ver = int(max((RES_DIR / "static" / n).stat().st_mtime for n in ("app.js", "app.css")))
    return render_template("index.html", catalog=catalog, samples=samples, ver=ver)


# ── 작업 (작업파일/<번호>/작업.json + 사진/) ──
def job_dir(job):
    if not re.fullmatch(r"[0-9a-f]{12}", job or ""):
        abort(400)
    return JOBS / job


def load_state(job):
    f = job_dir(job) / "작업.json"
    if not f.exists():
        abort(404)
    return json.loads(f.read_text(encoding="utf-8"))


def save_state(job, st):
    st["updated"] = time.time()
    (job_dir(job) / "작업.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")


def clean_pages(keys):
    keys = [k for k in dict.fromkeys(keys or []) if k in PAGES]
    return ["home"] + [k for k in keys if k != "home"]


@app.post("/api/job/new")
def job_new():
    job = uuid.uuid4().hex[:12]
    (job_dir(job) / "사진").mkdir(parents=True, exist_ok=True)
    return jsonify(ok=True, job=job)


@app.post("/api/photo/<job>")
def photo_add(job):
    """사진 칸(p1~p12, logo)에 사진 넣기. 같은 칸은 바꿔 넣는다."""
    folder = job_dir(job) / "사진"
    folder.mkdir(parents=True, exist_ok=True)
    slot = request.form.get("slot", "")
    f = request.files.get("file")
    if not (slot == "logo" or re.fullmatch(r"p([1-9]|1[0-2])", slot)) or not f or f.mimetype not in IMG_EXT:
        return jsonify(ok=False, error="사진 파일(jpg · png · webp)만 넣을 수 있어요."), 400
    for old in folder.glob(f"{slot}.*"):
        old.unlink()
    name = slot + IMG_EXT[f.mimetype]
    f.save(folder / name)
    return jsonify(ok=True, url=f"/jobs/{job}/photo/{name}?t={int(time.time())}")


@app.post("/api/photo/<job>/delete")
def photo_del(job):
    slot = (request.json or {}).get("slot", "")
    for old in (job_dir(job) / "사진").glob(f"{slot}.*"):
        if old.stem == slot:
            old.unlink()
    return jsonify(ok=True)


def job_photos(job):
    return {k: f"/jobs/{job}/photo/{f.name}" for k, f in photo_files(job_dir(job) / "사진").items()}


@app.get("/jobs/<job>/photo/<name>")
def job_photo(job, name):
    return send_from_directory(job_dir(job) / "사진", name)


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


@app.post("/api/generate")
def generate():
    """모든 페이지 문구 만들기: mode=ai (내 API 키) / sample (무료 예시 문구)"""
    body = request.json or {}
    job = body.get("job")
    folder = job_dir(job)
    if not folder.exists():
        abort(404)
    answers = body.get("answers") or {}
    pages = clean_pages(body.get("pages"))
    pf = photo_files(folder / "사진")
    slots = [k for k in pf if k != "logo"]
    cost = None
    old = json.loads((folder / "작업.json").read_text(encoding="utf-8")) if (folder / "작업.json").exists() else {}
    if body.get("mode") == "sync" and old.get("site"):
        # ④에서 페이지를 넣거나 뺐을 때: 고친 페이지는 그대로, 새 페이지만 예시 문구로
        have = {p["key"]: p for p in old["site"]["pages"]}
        fresh = {p["key"]: p for p in write_sample(answers, pages, slots)["pages"]}
        site = {**old["site"], "pages": [have.get(k) or fresh[k] for k in pages]}
        st = {**old, "answers": answers, "pages": pages, "site": site}
        save_state(job, st)
        return jsonify(ok=True, site=site, cost=None, sample=st.get("sample", True))
    if body.get("mode") == "ai":
        key = load_config().get("api_key")
        if not key:
            return jsonify(ok=False, error="먼저 오른쪽 위 🔑 내 API 키를 넣어 주세요.", need_key=True), 400
        photos = [(k, {".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}.get(pf[k].suffix, "image/jpeg"),
                   pf[k].read_bytes()) for k in slots]
        try:
            site, usd = write_with_claude(key, answers, pages, photos)
        except Exception as e:
            return jsonify(ok=False, error=friendly(e)), 500
        cost = add_cost(usd)
    else:
        site = write_sample(answers, pages, slots)
    st ={**old, "answers": answers, "pages": pages, "site": site, "sample": body.get("mode") != "ai"}
    save_state(job, st)
    return jsonify(ok=True, site=site, cost=cost, sample=st["sample"])


@app.post("/api/job/save")
def job_save():
    """화면에서 고친 내용 저장 (웹 링크 주소 · 사이트 번호는 그대로 둔다)"""
    body = request.json or {}
    job = body.get("job")
    if not job or not (job_dir(job) / "작업.json").exists():
        return jsonify(ok=False), 400
    st = load_state(job)
    for k in ("answers", "site", "slug", "sample"):
        if k in body:
            st[k] = body[k]
    if "pages" in body:
        st["pages"] = clean_pages(body["pages"])
    save_state(job, st)
    return jsonify(ok=True)


@app.get("/preview/<job>/<name>")
def preview(job, name):
    st = load_state(job)
    key = next((k for k, _, f in page_list(st) if f == name), None)
    if not key:
        abort(404)
    return render_page(st, key, job_photos(job), TEMPLATES, edit=request.args.get("edit") == "1")


@app.post("/api/publish")
def publish_web():
    body = request.json or {}
    job = body.get("job")
    st = load_state(job)
    cfg = load_config()
    token, account = cfg.get("cf_token"), cfg.get("cf_account")
    if not (token and account):
        return jsonify(ok=False, error="먼저 🌐 웹 링크 설정(Cloudflare 열쇠)을 해 주세요.", need_token=True), 400
    if body.get("slug") is not None:
        st["slug"] = body["slug"]
    try:
        project, url = publish.ensure_project(token, account, st.get("cf_project"), st.get("slug") or "", "site")
        st.pop("site_id", None)  # 예전 웹 링크(사이트 번호)는 더 안 써요
        st.update(cf_project=project, url=url)
        save_state(job, st)
        publish.deploy(token, account, project, site_files(st, job_dir(job) / "사진", TEMPLATES, url))
    except publish.PublishError as e:
        return jsonify(ok=False, error=str(e)), 500
    except Exception as e:
        return jsonify(ok=False, error=f"웹 링크를 만들지 못했어요: {e}"), 500
    return jsonify(ok=True, url=url)


@app.get("/api/download/<job>")
def download_zip(job):
    """완성 사이트 파일을 zip 으로 (다른 곳에 올리거나 보관용)"""
    st = load_state(job)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path, data in site_files(st, job_dir(job) / "사진", TEMPLATES, st.get("url", "")).items():
            z.writestr(path, data)
    buf.seek(0)
    name = re.sub(r'[\\/:*?"<>|\s]+', "_", (st.get("site") or {}).get("site", {}).get("name") or "웹사이트")[:40] or "웹사이트"
    return send_file(buf, mimetype="application/zip", as_attachment=True, download_name=f"{name}.zip")


@app.get("/api/jobs")
def jobs_list():
    cards = []
    if JOBS.exists():
        for folder in JOBS.iterdir():
            f = folder / "작업.json"
            if not f.exists():
                continue
            try:
                st = json.loads(f.read_text(encoding="utf-8"))
                photos = photo_files(folder / "사진")
                home = (st.get("site") or {}).get("pages", [{}])[0].get("hero", {})
                thumb = photos.get(home.get("image")) or next((p for k, p in photos.items() if k != "logo"), None)
                cards.append({"job": folder.name, "title": st["site"]["site"].get("name") or st["answers"].get("topic", ""),
                              "pages": len(st.get("pages") or []), "updated": st.get("updated", 0),
                              "topic": (st.get("answers") or {}).get("topic", ""), "url": st.get("url", ""),
                              "thumb": f"/jobs/{folder.name}/photo/{thumb.name}" if thumb else ""})
            except (ValueError, KeyError, OSError, IndexError, TypeError, AttributeError):
                pass
    cards.sort(key=lambda c: c["updated"], reverse=True)
    return jsonify(jobs=cards[:RECENT])


@app.get("/api/job/<job>")
def job_load(job):
    st = load_state(job)
    return jsonify(ok=True, job=job, photos=job_photos(job), **st)


@app.post("/api/job/<job>/delete")
def job_delete(job):
    folder = job_dir(job)
    if folder.exists() and folder.parent == JOBS:
        shutil.rmtree(folder)
    return jsonify(ok=True)


@app.post("/api/open-folder")
def open_folder():
    path = job_dir((request.json or {}).get("job"))
    if hasattr(os, "startfile") and path.exists():
        os.startfile(path)
        return jsonify(ok=True)
    return jsonify(ok=False, folder=str(path))


def port_free(port):
    with socket.socket() as s:
        if os.name != "nt":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def pick_port():
    """이미 켜진 웹사이트제작기가 있으면 끄고, 그래도 막혀 있으면 빈 번호를 찾는다"""
    if port_free(PORT):
        return PORT
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/shutdown", data=b"{}", method="POST",
                                     headers={"X-Site-Shutdown": "1", "Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=2).read()
        for _ in range(20):
            time.sleep(0.25)
            if port_free(PORT):
                return PORT
    except Exception:
        pass
    return next(p for p in range(PORT + 1, PORT + 50) if port_free(p))


def main():
    JOBS.mkdir(parents=True, exist_ok=True)
    port = pick_port()
    url = f"http://127.0.0.1:{port}"
    print("=" * 50)
    print("  웹사이트제작기가 켜졌어요.")
    print(f"  인터넷 창이 안 열리면 주소창에 {url}")
    print("  이 검은 창을 닫으면 프로그램이 꺼져요.")
    print("=" * 50)
    if not os.environ.get("SITE_NO_BROWSER"):
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
