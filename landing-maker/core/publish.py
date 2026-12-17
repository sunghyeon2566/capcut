"""완성한 랜딩을 수강생 본인의 Netlify(무료) 계정에 올려서 바로 쓸 수 있는 웹 링크를 만듭니다.

- 처음 한 번: Netlify 가입 → 개인 열쇠(Personal access token) 만들기 → 프로그램에 붙여넣기
- 같은 작업을 다시 올리면 같은 주소가 새 내용으로 바뀝니다 (작업 폴더의 out/_meta.json 에 사이트 번호 저장)
"""

import io
import json
import os
import re
import time
import urllib.error
import urllib.request
import zipfile

from license import open_url  # 백신 · 회사 인증서 환경에서도 HTTPS 가 되도록 같은 방법을 씁니다

API = os.environ.get("LANDING_NETLIFY_API", "https://api.netlify.com/api/v1")


class PublishError(Exception):
    pass


def _call(token, method, path, body=None, ctype="application/json", timeout=60):
    data = json.dumps(body).encode() if isinstance(body, (dict, list)) else body
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": f"Bearer {token}", "Content-Type": ctype, "User-Agent": "landing-maker"})
    try:
        with open_url(req, timeout) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        if e.code == 401:
            raise PublishError("Netlify 열쇠가 올바르지 않아요. 🌐 웹 링크 설정에서 열쇠를 다시 넣어 주세요.")
        if e.code == 404:
            raise LookupError(detail)
        if e.code == 422:
            raise ValueError(detail)
        if e.code == 403 and "credit" in detail.lower():
            raise PublishError("Netlify 무료 사용량(크레딧)이 다 떨어져서 이번 달에는 새로 올릴 수 없어요. "
                               "무료 계정은 한 달에 300크레딧이고, [웹 링크 만들기]를 한 번 누를 때마다 15크레딧 정도가 쓰여요(한 달에 약 20번). "
                               "이미 만든 링크는 그대로 열려요. 다음 달 1일쯤 다시 채워지거나, Netlify → Usage & billing 에서 남은 양을 확인해 주세요. "
                               "크레딧이 남아 있는데도 이 문구가 나오면 Netlify 쪽 오류라서 Netlify 고객센터(support)에 알려야 풀려요.")
        if e.code == 429:
            raise PublishError("Netlify 사용량이 잠시 많아요. 1분 뒤에 다시 해 주세요.")
        raise PublishError(f"Netlify 에서 오류가 났어요 ({e.code}): {detail}")
    except urllib.error.URLError as e:
        raise PublishError(f"인터넷 연결을 확인해 주세요. ({e.reason})")


def slug(text):
    """주소 이름: 영문 소문자 · 숫자 · - 만 (Netlify 규칙)"""
    s = re.sub(r"[^a-z0-9-]+", "-", (text or "").lower()).strip("-")
    return re.sub(r"-{2,}", "-", s)[:50]


def ensure_site(token, site_id, name):
    """작업마다 사이트 하나. 이미 있으면 그대로, 없으면 새로 만든다 → (site_id, https 주소)"""
    if site_id:
        try:
            site = _call(token, "GET", f"/sites/{site_id}")
            return site["id"], site.get("ssl_url") or site.get("url")
        except LookupError:
            pass  # Netlify 에서 지웠으면 새로 만든다
    want = slug(name)
    try:
        site = _call(token, "POST", "/sites", {"name": want} if want else {})
    except ValueError:
        if not want:
            raise PublishError("Netlify 사이트를 만들지 못했어요.")
        try:  # 이미 누가 쓰는 이름이면 뒤에 숫자를 붙여 한 번 더
            site = _call(token, "POST", "/sites", {"name": f"{want}-{int(time.time()) % 100000}"})
        except ValueError:
            site = _call(token, "POST", "/sites", {})
    return site["id"], site.get("ssl_url") or site.get("url")


def deploy(token, site_id, files):
    """files: {"index.html": bytes, "img/01.png": bytes, ...} 를 zip 으로 올리고 공개될 때까지 기다린다"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path, data in files.items():
            z.writestr(path, data)
    d = _call(token, "POST", f"/sites/{site_id}/deploys", buf.getvalue(), "application/zip", timeout=180)
    for _ in range(60):
        if d.get("state") == "ready":
            return d
        if d.get("state") == "error":
            raise PublishError(f"Netlify 에 올리지 못했어요: {d.get('error_message') or '알 수 없는 오류'}")
        time.sleep(1.5)
        d = _call(token, "GET", f"/deploys/{d['id']}")
    raise PublishError("올리는 데 시간이 오래 걸려요. 잠시 뒤에 링크를 열어 보세요.")
