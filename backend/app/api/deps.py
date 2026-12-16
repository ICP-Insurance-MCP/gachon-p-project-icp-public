"""로그인 세션과 공통 응답 처리."""
from fastapi import Cookie, HTTPException

from app.domain import accounts

COOKIE = "icp_sid"


def user(icp_sid: str | None = Cookie(default=None)):
    """로그인한 계정(id, login_id). 아니면 401."""
    u = accounts.session_user(icp_sid)
    if not u:
        raise HTTPException(401, "로그인 필요")
    return u


def found(v):
    if v is None:
        raise HTTPException(404, "조회 결과 없음")
    return v
