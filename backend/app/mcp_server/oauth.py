"""MCP 라이브러리의 OAuth 틀에 app.domain.connect 를 잇는다. 등록·허용·토큰 경로 자체는 라이브러리가 만든다."""
import datetime

import anyio
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import (AccessToken, AuthorizationCode, OAuthAuthorizationServerProvider, RefreshToken, RegistrationError,
                                      TokenError)
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

from app import config
from app.domain import connect
from app.domain.accounts import Account

RESOURCE = f"{config.BASE_URL}/mcp"   # 토큰을 쓸 수 있는 곳. 이 서버의 /mcp 하나뿐이다
PATHS = ("/authorize", "/token", "/register", "/revoke")   # 라이브러리가 받는 연결 경로(/.well-known/ 아래도 받는다)

settings = AuthSettings(
    issuer_url=config.BASE_URL, resource_server_url=RESOURCE, validate_token_resource=True,
    client_registration_options=ClientRegistrationOptions(enabled=True), revocation_options=RevocationOptions(enabled=True),
)


def _run(fn, *args):
    return anyio.to_thread.run_sync(fn, *args)   # 서비스 DB를 읽고 쓰므로 따로 돌린다


def _ts(at):
    return int(at.replace(tzinfo=datetime.timezone.utc).timestamp())


def _scopes(text):
    return text.split() if text else []


def _tokens(t):
    if not t:
        raise TokenError("invalid_grant", "이미 썼거나 기간이 지난 값")
    return OAuthToken(access_token=t["access"], refresh_token=t["refresh"], expires_in=t["expires_in"], scope=t["scope"] or None)


class Provider(OAuthAuthorizationServerProvider[AuthorizationCode, RefreshToken, AccessToken]):
    async def get_client(self, client_id):
        body = await _run(connect.client_body, client_id)
        return OAuthClientInformationFull.model_validate_json(body) if body else None

    async def register_client(self, client_info):
        if not client_info.redirect_uris or not all(connect.allowed_back(u) for u in client_info.redirect_uris):
            raise RegistrationError("invalid_redirect_uri", "돌아갈 주소는 https 이거나 이 컴퓨터(localhost)여야 함")
        await _run(connect.save_client, client_info.client_id, client_info.client_name, client_info.model_dump_json())

    async def authorize(self, client, params):
        """요청을 받아 두고 허용 화면으로 보낸다. 로그인과 허용은 화면에서 한다."""
        req = await _run(connect.open_request, client.client_id, params.model_dump(mode="json"))
        return f"{config.BASE_URL}/connect?req={req}"

    async def load_authorization_code(self, client, authorization_code):
        c = await _run(connect.code_info, client.client_id, authorization_code)
        if not c:
            return None
        return AuthorizationCode(code=authorization_code, scopes=c.get("scopes") or [], expires_at=_ts(c["expires_at"]), client_id=client.client_id,
                                 code_challenge=c["code_challenge"], redirect_uri=c["redirect_uri"],
                                 redirect_uri_provided_explicitly=c["redirect_uri_provided_explicitly"], resource=RESOURCE, subject=str(c["user_id"]))

    async def exchange_authorization_code(self, client, authorization_code):
        return _tokens(await _run(connect.use_code, authorization_code.code))

    async def load_refresh_token(self, client, refresh_token):
        t = await _run(connect.token_info, refresh_token, "refresh")
        if not t or t["client_id"] != client.client_id:
            return None
        return RefreshToken(token=refresh_token, client_id=t["client_id"], scopes=_scopes(t["scope"]), expires_at=_ts(t["expires_at"]),
                            resource=RESOURCE, subject=str(t["user_id"]))

    async def exchange_refresh_token(self, client, refresh_token, scopes):
        return _tokens(await _run(connect.renew, refresh_token.token, " ".join(scopes)))

    async def load_access_token(self, token):
        t = await _run(connect.token_info, token, "access")
        if not t:
            return None
        return AccessToken(token=token, client_id=t["client_id"], scopes=_scopes(t["scope"]), expires_at=_ts(t["expires_at"]),
                           resource=RESOURCE, subject=str(t["user_id"]), claims={"login_id": t["login_id"]})

    async def revoke_token(self, token):
        await _run(connect.revoke, token.token)


provider = Provider()


def caller():
    """지금 /mcp 요청을 보낸 계정. 도구가 조회 기록에 남긴다."""
    t = get_access_token()
    return Account(int(t.subject), t.claims["login_id"]) if t and t.subject else None
