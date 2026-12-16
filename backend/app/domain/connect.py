"""AI 도구 연결(OAuth): AI 도구 등록, 로그인한 사람의 허용, 토큰 발급·다시 받기·해제.

AI 도구는 주소만 알고 시작한다. 스스로 등록하고, 브라우저에서 사용자가 로그인해 허용하면 인증 코드를 받아 토큰으로 바꾼다.
토큰은 허용한 계정에 묶이고, 값은 해시만 저장한다.
"""
import datetime
import hashlib
import json
import secrets
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app import config
from app.data import store

NO_NAME = "이름 없는 AI 도구"
_LOCAL = ("localhost", "127.0.0.1", "::1")
_NEVER = ("javascript", "data", "vbscript", "file", "blob", "about")   # 브라우저가 주소로 넘어가지 않고 그 자리에서 실행하거나 여는 것들


def _hash(value):
    return hashlib.sha256((value or "").encode()).hexdigest()


def _after(**span):
    return store.now() + datetime.timedelta(**span)


def _back(redirect_uri, **params):
    """AI 도구로 돌아갈 주소에 결과 값을 붙인다."""
    u = urlsplit(redirect_uri)
    query = parse_qsl(u.query, keep_blank_values=True) + [(k, v) for k, v in params.items() if v is not None]
    return urlunsplit(u._replace(query=urlencode(query)))


# AI 도구 등록

def allowed_back(uri):
    """AI 도구가 등록하는 돌아갈 주소로 받아 줄 것인가. https, 이 컴퓨터로 돌아가는 http, 앱이 여는 주소(cursor:// 등)만 받는다."""
    u = urlsplit(str(uri))
    if u.scheme == "https":
        return bool(u.hostname)
    if u.scheme == "http":
        return u.hostname in _LOCAL
    return bool(u.scheme) and u.scheme not in _NEVER


def save_client(client_id, name, body):
    store.save_client(client_id, " ".join(str(name or "").split())[:120] or NO_NAME, body)


def client_body(client_id):
    c = store.client(client_id) if client_id else None
    return c["body"] if c else None


# 연결 요청과 허용

def open_request(client_id, params):
    """AI 도구의 연결 요청을 받아 두고 요청 번호를 돌려준다. 허용 화면이 이 번호로 요청을 찾는다."""
    req = secrets.token_urlsafe(32)
    store.add_request(req, client_id, json.dumps(params, ensure_ascii=False), _after(minutes=config.CONNECT_MINUTES))
    return req


def request_info(req):
    """허용 화면에 보여 줄 내용: AI 도구 이름과 돌아갈 곳. 없거나 기간이 지났으면 None."""
    r = store.open_request(req) if req else None
    if not r:
        return None
    return {"client": r["name"], "back": urlsplit(json.loads(r["body"])["redirect_uri"]).netloc}


def decide(req, user_id, allow):
    """허용 또는 거절하고 AI 도구로 돌아갈 주소를 돌려준다. 없거나 기간이 지난 요청이면 None."""
    r = store.open_request(req) if req else None
    if not r:
        return None
    p = json.loads(r["body"])
    if not allow:
        store.drop_request(req)
        return _back(p["redirect_uri"], error="access_denied", state=p.get("state"))
    code = secrets.token_urlsafe(32)
    if not store.approve_request(req, user_id, _hash(code), _after(minutes=config.CODE_MINUTES)):
        return None
    return _back(p["redirect_uri"], code=code, state=p.get("state"))


def code_info(client_id, code):
    """인증 코드에 딸린 요청 내용과 허용한 계정. 그 AI 도구의 코드가 아니면 None."""
    r = store.code(_hash(code), client_id) if code else None
    return {**json.loads(r["body"]), "user_id": r["user_id"], "expires_at": r["expires_at"]} if r else None


# 토큰

def _issue(grant_id, client_id, user_id, scope, granted_at, spent=None):
    access, refresh = "icp_at_" + secrets.token_urlsafe(32), "icp_rt_" + secrets.token_urlsafe(32)
    base = {"grant_id": grant_id, "client_id": client_id, "user_id": user_id, "scope": scope, "granted_at": granted_at}
    rows = [{**base, "token_hash": _hash(access), "kind": "access", "expires_at": _after(minutes=config.ACCESS_MINUTES)},
            {**base, "token_hash": _hash(refresh), "kind": "refresh", "expires_at": _after(days=config.CONNECTION_DAYS)}]
    if not store.put_tokens(rows, spent):
        return None
    return {"access": access, "refresh": refresh, "expires_in": config.ACCESS_MINUTES * 60, "scope": scope}


def use_code(code):
    """인증 코드를 토큰으로 바꾼다. 코드는 한 번만 쓸 수 있다."""
    r = store.take_code(_hash(code)) if code else None
    if not r or r["user_id"] is None:
        return None
    scope = " ".join(json.loads(r["body"]).get("scopes") or [])
    return _issue(secrets.token_hex(16), r["client_id"], r["user_id"], scope, store.now())


def token_info(token, kind):
    """살아 있는 토큰의 계정과 연결. 기간이 지났거나 막힌 계정이면 None."""
    return store.token(_hash(token), kind) if token else None


def renew(refresh, scope=None):
    """다시 받기용 토큰으로 새 토큰 한 쌍을 낸다. 쓴 토큰은 바로 못 쓰게 된다."""
    r = token_info(refresh, "refresh")
    if not r:
        return None
    return _issue(r["grant_id"], r["client_id"], r["user_id"], r["scope"] if scope is None else scope, r["granted_at"], spent=r["token_hash"])


def revoke(token):
    """토큰 하나가 속한 연결을 끊는다(AI 도구 쪽에서 로그아웃할 때)."""
    r = token_info(token, "access") or token_info(token, "refresh")
    if r:
        store.drop_grant(r["grant_id"])


# 연결 화면

def connections(user_id):
    local = lambda at: at.replace(tzinfo=datetime.timezone.utc).astimezone().strftime("%m-%d %H:%M")   # 저장은 UTC, 화면에는 서버 시간대로
    return [{"id": g["grant_id"], "client": g["name"], "since": local(g["granted_at"])} for g in store.grants(user_id)]


def disconnect(user_id, grant_id):
    return store.drop_grant(grant_id, user_id)
