"""AI 도구 연결 화면: 연결 방법과 연결된 AI 도구, 연결 요청 허용, AI 도구가 만든 PDF 내려받기."""
import os
from urllib.parse import quote

from fastapi import APIRouter, Body, Cookie, Depends, HTTPException, Query
from fastapi.responses import FileResponse, RedirectResponse

from app import config
from app.api.deps import found, user
from app.domain import accounts, connect
from app.domain.accounts import Account
from app.mcp_server import server

router = APIRouter()


@router.get("/api/mcp")
def info(u: Account = Depends(user)):
    return server.info(u)


@router.delete("/api/mcp/connections/{grant_id}")
def disconnect(grant_id: str, u: Account = Depends(user)):
    connect.disconnect(u.id, grant_id)
    return server.info(u)


@router.get("/api/connect")
def request_info(req: str = Query(""), u: Account = Depends(user)):
    """허용 화면에 보여 줄 연결 요청."""
    return found(connect.request_info(req))


@router.post("/api/connect")
def decide(b: dict = Body(...), u: Account = Depends(user)):
    """연결 요청을 허용하거나 거절한다. 화면은 돌려받은 주소로 넘어가 AI 도구로 돌아간다."""
    return {"url": found(connect.decide(str(b.get("req") or ""), u.id, b.get("allow") is True))}


@router.get("/reports/{fname}")
def report_file(fname: str, icp_sid: str | None = Cookie(default=None)):
    """AI 도구가 만든 PDF. 로그인한 브라우저에서 받는다."""
    name = os.path.basename(fname)
    if not accounts.session_user(icp_sid):
        return RedirectResponse(f"/login?next={quote('/reports/' + name, safe='')}", status_code=302)
    path = config.REPORT_DIR / name
    if not path.exists():
        raise HTTPException(404, "파일 없음")
    return FileResponse(path, media_type="application/pdf", filename=name)
