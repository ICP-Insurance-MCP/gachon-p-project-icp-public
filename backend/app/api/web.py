"""빌드한 화면(frontend/dist) 내보내기. 서버 하나로 화면까지 띄우려고 둔다."""
import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import config

router = APIRouter()


def mount_assets(api):
    assets = config.WEB_DIR / "assets"
    if assets.is_dir():
        api.mount("/assets", StaticFiles(directory=assets), name="assets")


@router.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    """화면 주소(/borrower/9000001 등)는 모두 index.html 로 보낸다. 화면 안에서 주소를 해석한다."""
    if path.startswith(("api/", "mcp", ".well-known/")):
        raise HTTPException(404, "없는 경로")
    name = os.path.basename(path)
    if "." in name and (config.WEB_DIR / name).is_file():
        return FileResponse(config.WEB_DIR / name)
    index = config.WEB_DIR / "index.html"
    if not index.exists():
        return JSONResponse({"error": "화면 빌드 없음. frontend 에서 npm run build 를 먼저 실행"}, status_code=503)
    return FileResponse(index, headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY"})   # 허용 화면을 다른 사이트가 틀 안에 넣지 못하게 한다
