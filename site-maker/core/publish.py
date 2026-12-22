"""완성한 웹사이트를 수강생 본인의 Cloudflare Pages(무료) 계정에 올려서 바로 쓸 수 있는 웹 링크를 만듭니다.

- 처음 한 번: Cloudflare 가입 → API 토큰(열쇠) 만들기 → 프로그램에 붙여넣기
- 무료: 한 달 500번까지 올리기, 방문자 수 · 사진 보기에는 돈이 들지 않아요. 처음부터 누구나 열 수 있어요(공개).
- 같은 작업을 다시 올리면 같은 주소(https://○○○.pages.dev)가 새 내용으로 바뀝니다.

올리는 방식은 Cloudflare 공식 도구(wrangler pages deploy)와 같아요:
  업로드 토큰 받기 → 없는 파일만 올리기 → 파일 목록(manifest)으로 배포 만들기
"""

import base64
import json
import mimetypes
import os
import re
import secrets
import time
import urllib.error
import urllib.request

from blake3 import blake3

from license import open_url  # 백신 · 회사 인증서 환경에서도 HTTPS 가 되도록 같은 방법을 씁니다

API = os.environ.get("CF_API", "https://api.cloudflare.com/client/v4")
UA = os.environ.get("CF_UA", "deepmark-maker")
BRANCH = "main"
BUCKET = 30 * 1024 * 1024  # 한 번에 올리는 양 (base64 기준)


class PublishError(Exception):
    pass


class _NotFound(Exception):
    pass


class _Exists(Exception):
    pass


def _errors(raw):
    try:
        j = json.loads(raw)
        return j.get("errors") or [], j
    except ValueError:
        return [], None


def _call(token, method, path, body=None, ctype="application/json", timeout=60):
    data = json.dumps(body).encode() if isinstance(body, (dict, list)) else body
    headers = {"Authorization": f"Bearer {token}", "User-Agent": UA}
    if data is not None:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    try:
        with open_url(req, timeout) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        errs, _ = _errors(raw)
        msg = " / ".join(f"{x.get('code')}: {x.get('message')}" for x in errs) or raw[:300]
        low = msg.lower()
        if e.code == 404 or "not found" in low or "8000007" in msg:
            raise _NotFound(msg)
        if "already exist" in low or "8000002" in msg:
            raise _Exists(msg)
        if e.code in (401, 403) or "authentication" in low or "10000" in msg:
            raise PublishError("Cloudflare 열쇠(API 토큰)가 맞지 않거나 권한이 모자라요. "
                               "🌐 웹 링크 설정의 2번을 다시 보고, 권한을 'Cloudflare Pages - Edit'로 만든 열쇠를 넣어 주세요.")
        if e.code == 429:
            raise PublishError("Cloudflare 사용량이 잠시 많아요. 1분 뒤에 다시 해 주세요.")
        if "limit" in low or "quota" in low:
            raise PublishError(f"Cloudflare 무료 한도에 걸렸어요. (한 달 500번 올리기) 다음 달에 다시 해 주세요. ({msg})")
        raise PublishError(f"Cloudflare 에서 오류가 났어요 ({e.code}): {msg}")
    except urllib.error.URLError as e:
        raise PublishError(f"인터넷 연결을 확인해 주세요. ({e.reason})")
    errs, j = _errors(raw)
    if j is None:
        raise PublishError("Cloudflare 에서 알 수 없는 답이 왔어요. 잠시 뒤 다시 해 주세요.")
    if j.get("success") is False:
        raise PublishError("Cloudflare 오류: " + " / ".join(str(x.get("message")) for x in errs))
    return j.get("result")


# ── 계정 ──
def find_account(token):
    """열쇠로 들어갈 수 있는 Cloudflare 계정 → (계정 ID, 계정 이름)"""
    accts = _call(token, "GET", "/accounts?per_page=50") or []
    if not accts:
        raise PublishError("열쇠는 맞는데 계정을 찾지 못했어요. 열쇠를 만들 때 'Account Settings - Read' 권한도 넣거나, "
                           "아래 '계정 ID' 칸에 직접 넣어 주세요.")
    a = accts[0]
    return a["id"], a.get("name") or ""


def check_account(token, account):
    """직접 넣은 계정 ID 가 이 열쇠로 Pages 를 쓸 수 있는지"""
    try:
        _call(token, "GET", f"/accounts/{account}/pages/projects")
    except _NotFound:
        raise PublishError("계정 ID 를 찾지 못했어요. dash.cloudflare.com 주소창의 32자리 글자를 다시 복사해 주세요.")


# ── 프로젝트(사이트 하나 = 주소 하나) ──
def slug(text):
    """주소 이름: 영문 소문자 · 숫자 · - 만 (Cloudflare 규칙, 58자까지)"""
    s = re.sub(r"[^a-z0-9-]+", "-", (text or "").lower())
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return s[:50].strip("-")


def _url(p):
    return "https://" + (p.get("subdomain") or f"{p['name']}.pages.dev")


def ensure_project(token, account, project, want, prefix="page"):
    """작업마다 프로젝트 하나. 이미 있으면 그대로, 없으면 새로 만든다 → (프로젝트 이름, https 주소)"""
    base = f"/accounts/{account}/pages/projects"
    if project:
        try:
            return project, _url(_call(token, "GET", f"{base}/{project}"))
        except _NotFound:
            pass  # Cloudflare 에서 지웠으면 새로 만든다
    want = slug(want)
    names = ([want] if want else []) + [f"{want or prefix}-{secrets.token_hex(3)}" for _ in range(3)]
    for name in names:
        try:
            p = _call(token, "POST", base, {"name": name, "production_branch": BRANCH})
            return p["name"], _url(p)
        except _Exists:
            continue  # 이 계정에 같은 이름이 있으면 뒤에 글자를 붙여 다시
    raise PublishError("Cloudflare 에 사이트를 만들지 못했어요. 주소 이름을 바꿔서 다시 해 주세요.")


# ── 올리기 ──
def _hash(path, data):
    ext = path.rsplit(".", 1)[-1] if "." in path.rsplit("/", 1)[-1] else ""
    return blake3((base64.b64encode(data).decode() + ext).encode()).hexdigest()[:32]


def _ctype(path):
    t = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return t + "; charset=utf-8" if t.startswith("text/") or t in ("application/javascript", "application/json") else t


def _multipart(fields):
    b = "----dmk" + secrets.token_hex(12)
    out = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n'.encode() + v.encode() + b"\r\n"
                   for k, v in fields.items()) + f"--{b}--\r\n".encode()
    return out, f"multipart/form-data; boundary={b}"


def deploy(token, account, project, files):
    """files: {"index.html": bytes, "img/01.png": bytes, ...} 를 올리고 공개될 때까지 기다린다"""
    base = f"/accounts/{account}/pages/projects/{project}"
    items = [(p.lstrip("/"), d, _hash(p, d)) for p, d in files.items()]
    jwt = (_call(token, "GET", f"{base}/upload-token") or {}).get("jwt")
    if not jwt:
        raise PublishError("Cloudflare 업로드 허가를 받지 못했어요. 잠시 뒤 다시 해 주세요.")
    hashes = sorted({h for _, _, h in items})
    missing = set(_call(jwt, "POST", "/pages/assets/check-missing", {"hashes": hashes}) or [])
    batch, size, seen = [], 0, set()
    for p, d, h in sorted(items, key=lambda x: -len(x[1])):
        if h not in missing or h in seen:
            continue
        seen.add(h)
        v = base64.b64encode(d).decode()
        if batch and size + len(v) > BUCKET:
            _call(jwt, "POST", "/pages/assets/upload", batch, timeout=180)
            batch, size = [], 0
        batch.append({"key": h, "value": v, "metadata": {"contentType": _ctype(p)}, "base64": True})
        size += len(v)
    if batch:
        _call(jwt, "POST", "/pages/assets/upload", batch, timeout=180)
    try:
        _call(jwt, "POST", "/pages/assets/upsert-hashes", {"hashes": hashes})
    except PublishError:
        pass  # 다음에 올릴 때 조금 느려질 뿐 이번 배포에는 영향 없음
    body, ctype = _multipart({"manifest": json.dumps({"/" + p: h for p, _, h in items}), "branch": BRANCH})
    d = _call(token, "POST", f"{base}/deployments", body, ctype, timeout=180) or {}
    for _ in range(40):
        st = d.get("latest_stage") or {}
        if st.get("status") == "failure":
            raise PublishError("Cloudflare 에 올리지 못했어요. 잠시 뒤 다시 해 주세요.")
        if st.get("name") == "deploy" and st.get("status") == "success":
            return d
        time.sleep(1.5)
        d = _call(token, "GET", f"{base}/deployments/{d['id']}") or d
    return d  # 올리기는 끝났고 반영만 남은 상태 — 링크는 잠시 뒤 열려요
