"""로그인·로그아웃."""
from fastapi import APIRouter, Body, Cookie, Depends, HTTPException, Response

from app import config
from app.api.deps import COOKIE, user
from app.domain import accounts, period
from app.domain.accounts import Account
from app.domain.metrics import metrics

router = APIRouter(prefix="/api")


@router.post("/login")
def login(res: Response, b: dict = Body(...)):
    sid = accounts.login(b.get("id"), b.get("pw"))
    if not sid:
        raise HTTPException(401, "아이디 또는 비밀번호 불일치")
    res.set_cookie(COOKIE, sid, httponly=True, samesite="lax", path="/", secure=config.BASE_URL.startswith("https://"),
                   max_age=config.SESSION_DAYS * 86400)
    return {"id": b["id"]}


@router.post("/logout")
def logout(res: Response, icp_sid: str | None = Cookie(default=None)):
    accounts.logout(icp_sid)
    res.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(u: Account = Depends(user)):
    return {"id": u.login_id, "total": len(metrics()), "base_ym": period.base_ym()}
