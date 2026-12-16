"""
딥마크온클래스 인증 (A. 컴퓨터별 인증키 + B. 이름 표시)

- 기기 코드: 이 컴퓨터만의 코드 (윈도우 고유번호로 만듦)
- 인증키: 강사님의 '인증키 발급기'만 만들 수 있는 서명 (이름, 사용 기한, 기기 코드가 들어 있음)
  → 다른 컴퓨터에서는 기기 코드가 달라서 같은 키가 안 통해요
- 프로그램 안에는 '확인용 열쇠(공개키)'만 들어 있어서, 프로그램을 뜯어봐도 키를 새로 만들 수 없어요
- 사용 정지: 강사님 발급기의 [🚫 사용 정지]가 인터넷의 '정지 명단'(인증키 지문만, 이름 없음)에 올리면,
  프로그램이 켤 때와 1시간마다 명단을 확인해서 멈춰요. 인터넷이 안 되면 14일까지는 그냥 쓸 수 있어요.
"""

import base64
import datetime
import hashlib
import json
import os
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from typing import Optional

# 강사님 발급기의 공개키 (발급기에서 처음 한 번 만든 값)
PUBLIC_KEY = "eElDnqhFZkjkymfEm_z3tjae-IIRpdSg9khL2qXFvck"

# 사용 정지 명단: 발급기가 이 저장소의 이 파일을 고친다 (인증키 지문 16자리만 · 이름 등 개인정보 없음)
REVOKE_REPO, REVOKE_PATH, REVOKE_BRANCH = "sunghyeon2566/capcut", "license/revoked.json", "main"
REVOKE_URL = f"https://raw.githubusercontent.com/{REVOKE_REPO}/{REVOKE_BRANCH}/{REVOKE_PATH}"
GRACE_DAYS = 14     # 인터넷 확인이 안 돼도 마지막 확인 뒤 이만큼은 그냥 쓴다
RECHECK = 3600      # 켜 둔 동안 다시 확인하는 간격(초)
RETRY = 60          # 멈춘 상태에서 다시 확인하는 간격(초) → 강사님이 다시 허용하거나 인터넷이 돌아오면 저절로 풀린다
STOPPED = "강사님이 이 인증키의 사용을 멈췄어요. 강사님께 문의하세요."


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def key_id(key: str) -> str:
    """인증키 지문 (정지 명단에 올리는 값). 키에서 거꾸로 이름 · 기기를 알아낼 수 없다"""
    return hashlib.sha256("".join((key or "").split()).encode()).hexdigest()[:16]


def _ssl() -> ssl.SSLContext:
    ctx = ssl.create_default_context()   # 윈도우 인증서 저장소
    try:
        import certifi
        ctx.load_verify_locations(certifi.where())
    except Exception:
        pass
    return ctx


def _contexts() -> list:
    """인증서 확인 방법들: ① 윈도우와 똑같이(truststore: 백신 HTTPS 검사 · 처음 보는 루트 인증서도) ② 윈도우 저장소 + certifi 묶음"""
    out = []
    try:
        import truststore
        out.append(truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
    except Exception:
        pass
    out.append(_ssl())
    return out


def open_url(req, timeout: float):
    """인증서 확인이 실패하면 다음 방법으로 다시 (그 밖의 오류는 그대로)"""
    last = None
    for ctx in _contexts():
        try:
            return urllib.request.urlopen(req, timeout=timeout, context=ctx)
        except urllib.error.HTTPError:
            raise
        except urllib.error.URLError as e:
            if not isinstance(e.reason, ssl.SSLError):
                raise
            last = e
        except ssl.SSLError as e:
            last = e
    raise last


def fetch_revoked(url: Optional[str] = None, timeout: float = 6.0) -> Optional[set]:
    """정지 명단(인증키 지문 묶음). 인터넷이 안 되면 None, 명단 파일이 아직 없으면 빈 묶음"""
    url = url or REVOKE_URL
    req = urllib.request.Request(f"{url}?t={int(time.time() // 60)}",
                                 headers={"User-Agent": "deepmark-license", "Cache-Control": "no-cache"})
    try:
        with open_url(req, timeout) as r:
            data = json.loads(r.read().decode("utf-8-sig"))
        return {str(x).strip().lower() for x in (data.get("revoked") or [])}
    except urllib.error.HTTPError as e:
        return set() if e.code == 404 else None
    except Exception:
        return None


def _state_dir(folder: str) -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "DeepmarkOnClass" if os.environ.get("LOCALAPPDATA") else ".deepmark")
    try:
        os.makedirs(d, exist_ok=True)
        return d
    except OSError:
        return folder


def _machine_id() -> str:
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography",
                                0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
                return winreg.QueryValueEx(k, "MachineGuid")[0]
        except OSError:
            pass
        try:
            out = subprocess.run(["wmic", "csproduct", "get", "uuid"], capture_output=True, text=True,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            return out.split()[-1]
        except Exception:
            pass
    for p in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        if os.path.exists(p):
            return open(p).read().strip()
    return str(uuid.getnode())


def device_code() -> str:
    """사람이 읽기 쉬운 기기 코드 (예: 3F9A-12CD-77B0)"""
    h = hashlib.sha256(("deepmark|" + _machine_id()).encode()).hexdigest().upper()[:12]
    return "-".join(h[i:i + 4] for i in range(0, 12, 4))


def _message(product: str, device: str, info: dict) -> bytes:
    return f"{product}|{device.upper()}|{json.dumps(info, ensure_ascii=False, sort_keys=True)}".encode()


def make_key(private_key_b64: str, product: str, device: str, name: str, expires: str = "") -> str:
    """[발급기 전용] 인증키 만들기"""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    sk = Ed25519PrivateKey.from_private_bytes(_b64d(private_key_b64))
    info = {"n": name.strip(), "e": expires.strip()}
    sig = sk.sign(_message(product, device.strip(), info))
    return "DMK-" + _b64e(json.dumps(info, ensure_ascii=False).encode()) + "." + _b64e(sig)


def new_keypair() -> tuple:
    """[발급기 전용] 비밀키 / 공개키 한 쌍 만들기"""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization as ser
    sk = Ed25519PrivateKey.generate()
    priv = sk.private_bytes(ser.Encoding.Raw, ser.PrivateFormat.Raw, ser.NoEncryption())
    pub = sk.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)
    return _b64e(priv), _b64e(pub)


def check_key(product: str, key: str, device: Optional[str] = None,
              public_key: Optional[str] = None) -> dict:
    """인증키 확인. 맞으면 {'name': 이름, 'expires': 기한}, 틀리면 ValueError"""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    pub = public_key or PUBLIC_KEY
    if not pub:
        raise ValueError("프로그램에 확인용 열쇠가 없어요. 강사님께 문의하세요.")
    key = "".join((key or "").split())
    try:
        assert key.startswith("DMK-")
        body, sig = key[4:].split(".")
        info = json.loads(_b64d(body))
        Ed25519PublicKey.from_public_bytes(_b64d(pub)).verify(
            _b64d(sig), _message(product, device or device_code(), info))
    except InvalidSignature:
        raise ValueError("이 컴퓨터(또는 이 프로그램)용 인증키가 아니에요. 기기 코드를 다시 확인해서 강사님께 보내 주세요.")
    except Exception:
        raise ValueError("인증키 모양이 올바르지 않아요. 받은 키를 빠짐없이 그대로 붙여넣어 주세요.")
    if info.get("e") and datetime.date.today().isoformat() > info["e"]:
        raise ValueError(f"사용 기한({info['e']})이 지났어요. 강사님께 문의하세요.")
    return {"name": info.get("n", ""), "expires": info.get("e", "")}


class License:
    """프로그램 안에서 쓰는 인증 상태 (license.json 에 저장, 정지 명단 확인 결과는 사용자 폴더에)"""

    def __init__(self, product: str, folder: str, state_dir: Optional[str] = None, url: Optional[str] = None):
        self.product, self.file, self.url = product, os.path.join(folder, "license.json"), url
        self.state_file = os.path.join(state_dir or _state_dir(folder), f"check_{product}.json")
        self.info, self.error, self.kid, self.st = None, "", "", {}
        self._lock, self._checking, self._tried = threading.Lock(), False, 0.0
        self.load()

    # ── 정지 명단 확인 결과 ({"id": 지문, "first": 처음 쓴 날, "last_ok": 마지막 확인, "revoked": 정지?})
    def _load_state(self) -> None:
        try:
            with open(self.state_file, encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, ValueError):
            st = {}
        self.st = st if isinstance(st, dict) and st.get("id") == self.kid else {"id": self.kid}
        if not self.st.get("first"):
            self._save_state(first=datetime.date.today().isoformat())

    def _save_state(self, **kw) -> None:
        self.st = {**self.st, **kw}
        try:
            tmp = self.state_file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.st, f)
            os.replace(tmp, self.state_file)
        except OSError:
            pass

    def check(self, wait: bool = False) -> None:
        """인터넷에서 정지 명단 확인 (wait=False 면 뒤에서 조용히)"""
        with self._lock:
            if self._checking or not self.kid:
                return
            self._checking, self._tried = True, time.time()
        kid = self.kid

        def run():
            try:
                rev = fetch_revoked(self.url)
                if rev is not None and kid == self.kid:
                    self._save_state(last_ok=datetime.date.today().isoformat(), revoked=kid in rev)
            finally:
                self._checking = False
        if wait:
            run()
        else:
            threading.Thread(target=run, daemon=True).start()

    def _blocked(self) -> str:
        if self.st.get("revoked"):
            return STOPPED
        last = self.st.get("last_ok") or self.st.get("first")
        try:
            gap = (datetime.date.today() - datetime.date.fromisoformat(last)).days if last else 0
        except ValueError:
            gap = 0
        if gap > GRACE_DAYS:
            return (f"인증 확인을 위해 인터넷 연결이 필요해요 (마지막 확인 {last}). "
                    "인터넷을 연결하면 1분 안에 다시 쓸 수 있어요. (F5로 화면 새로 고침)")
        return ""

    # ── 인증키 ─────────────────────────────────────
    def load(self) -> None:
        self.info, self.error, self.kid = None, "", ""
        if not os.path.exists(self.file):
            return
        try:
            with open(self.file, encoding="utf-8") as f:
                key = json.load(f).get("key", "")
            self.info = check_key(self.product, key)
            self.kid = key_id(key)
        except ValueError as e:
            self.error = str(e)
            return
        self._load_state()
        self.check()

    def activate(self, key: str) -> dict:
        info = check_key(self.product, key)
        kid = key_id(key)
        rev = fetch_revoked(self.url)
        if rev is not None and kid in rev:
            raise ValueError(STOPPED)
        with open(self.file, "w", encoding="utf-8") as f:
            json.dump({"key": "".join(key.split())}, f)
        self.info, self.error, self.kid = info, "", kid
        self._load_state()
        if rev is not None:
            self._save_state(last_ok=datetime.date.today().isoformat(), revoked=False)
        self._tried = time.time()
        return info

    @property
    def ok(self) -> bool:
        if self.info and self.info["expires"] and datetime.date.today().isoformat() > self.info["expires"]:
            self.error, self.info = f"사용 기한({self.info['expires']})이 지났어요. 강사님께 문의하세요.", None
        if not self.info:
            return False
        why = self._blocked()
        if time.time() - self._tried > (RETRY if why else RECHECK):
            self.check()
        self.error = why
        return not why

    def status(self) -> dict:
        ok = self.ok
        return {"ok": ok, "name": (self.info or {}).get("name", ""),
                "expires": (self.info or {}).get("expires", ""), "device": device_code(), "error": self.error}
