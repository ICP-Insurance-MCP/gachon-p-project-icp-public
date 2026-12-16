"""계정과 로그인 세션. 계정을 만드는 화면은 없고 scripts.add_user 로만 넣는다."""
import base64
import datetime
import hashlib
import secrets
from typing import NamedTuple

from app import config
from app.data import store

_N, _R, _P = 2 ** 14, 8, 1   # scrypt 세기
_state = {"first": False}


class Account(NamedTuple):
    id: int
    login_id: str


def hash_password(pw):
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=_N, r=_R, p=_P)
    return f"scrypt${_N}${_R}${_P}${base64.b64encode(salt).decode()}${base64.b64encode(h).decode()}"


def _matches(pw, stored):
    try:
        _, n, r, p, salt, h = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p))
        return secrets.compare_digest(got, base64.b64decode(h))
    except ValueError:
        return False


def _sid_hash(sid):
    return hashlib.sha256((sid or "").encode()).hexdigest()


def count():
    return store.user_count()


def wait_ready():
    store.wait_ready()


def ensure_first():
    """계정이 하나도 없으면 환경 변수의 계정을 첫 계정으로 넣는다."""
    if _state["first"]:
        return
    if store.user_count() == 0:
        for login_id, pw in config.USERS.items():
            store.save_user(login_id, hash_password(pw))
    _state["first"] = True


def set_password(login_id, pw):
    """계정을 넣거나 비밀번호를 바꾼다(scripts.add_user)."""
    return store.save_user(login_id, hash_password(pw))


def login(login_id, pw):
    """맞으면 세션 값(쿠키에 넣을 값), 아니면 None."""
    ensure_first()
    u = store.user_by_login(str(login_id or ""))
    if not u or not u["active"] or not _matches(str(pw or ""), u["password_hash"]):
        return None
    sid = secrets.token_urlsafe(24)
    store.add_session(_sid_hash(sid), u["id"], store.now() + datetime.timedelta(days=config.SESSION_DAYS))
    return sid


def session_user(sid):
    u = store.session_user(_sid_hash(sid)) if sid else None
    return Account(**u) if u else None


def logout(sid):
    if sid:
        store.drop_session(_sid_hash(sid))
