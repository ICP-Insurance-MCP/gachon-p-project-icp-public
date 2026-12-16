"""조회 서버 + MCP 서버를 한 주소로 묶는다.

실행: uv run python -m app.main   ->  http://127.0.0.1:8770
- /api/...  웹 화면용 조회 API (계정으로 로그인)
- /mcp      AI 도구용 MCP (브라우저 로그인으로 연결. /authorize, /token 같은 연결 경로도 MCP 서버가 받는다)
- 그 밖     빌드한 화면
세 길 모두 app.domain 의 같은 계산을 쓴다.
"""
import contextlib

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app import config
from app.api import auth, borrowers, criteria, plugin, web
from app.domain import accounts
from app.mcp_server import oauth
from app.mcp_server.server import asgi as mcp_asgi


@contextlib.asynccontextmanager
async def lifespan(_):
    async with mcp_asgi.router.lifespan_context(mcp_asgi):   # MCP 세션 관리자를 웹 서버와 같이 켜고 끈다
        yield


def create_api():
    api = FastAPI(title="ICP 보험 위험 지표 조회", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
    for r in (auth.router, borrowers.router, criteria.router, plugin.router):
        api.include_router(r)
    web.mount_assets(api)
    api.include_router(web.router)   # 모든 주소를 받으므로 맨 뒤에 둔다

    @api.exception_handler(HTTPException)
    def http_error(_, e: HTTPException):
        return JSONResponse({"error": e.detail}, status_code=e.status_code)

    return api


api = create_api()


async def app(scope, receive, send):
    """/mcp 와 AI 도구 연결 경로는 MCP 서버로, 나머지는 웹 API로 보낸다. 토큰 확인은 MCP 서버가 한다."""
    if scope["type"] == "http":
        path = scope["path"].rstrip("/")
        if path == "/mcp":
            return await mcp_asgi({**scope, "path": "/mcp", "raw_path": b"/mcp"}, receive, send)
        if path in oauth.PATHS or path.startswith("/.well-known/"):
            return await mcp_asgi(scope, receive, send)
    await api(scope, receive, send)


def run():
    if not config.DB.exists():
        raise SystemExit(f"{config.DB} 없음. 먼저 uv run python -m scripts.build_db <모의DB 폴더> 실행")
    accounts.wait_ready()
    if not config.LOCAL and accounts.count() == 0 and "test" in config.USERS.values():   # 첫 계정을 넣을 때만 본다
        raise SystemExit("밖에서 접속하는 주소(ICP_BASE_URL)로 처음 켤 때는 ICP_PASSWORD 를 정해야 함")
    accounts.ensure_first()
    print(config.BASE_URL, "· MCP", config.BASE_URL + "/mcp", f"· 듣는 주소 {config.HOST}:{config.PORT}", flush=True)
    uvicorn.run(app, host=config.HOST, port=config.PORT, log_level="warning")


if __name__ == "__main__":
    run()
