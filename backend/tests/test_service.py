"""서비스 DB: 계정, 로그인 세션, AI 도구 연결, 기준값 이력. 조회용 DB 없이 돈다."""
import datetime
import json

import pytest

from app import config
from app.data import store
from app.domain import accounts, audit, connect, criteria
from tests.conftest import wipe


@pytest.fixture(autouse=True)
def empty():
    wipe()
    yield
    wipe()


def test_service_db_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@host:5432/db")
    assert config._service_db() == "postgresql+psycopg://u:p@host:5432/db"
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@host/db")
    assert config._service_db() == "postgresql+psycopg://u:p@host/db"
    monkeypatch.delenv("DATABASE_URL")
    assert config._service_db() == f"sqlite:///{config.DATA_DIR / 'service.db'}"


def test_first_account_from_env(monkeypatch):
    accounts.ensure_first()
    u = store.user_by_login("test")
    assert accounts.count() == 1 and u["password_hash"].startswith("scrypt$") and "test" not in u["password_hash"].split("$")
    # 계정이 있으면 환경 변수 계정을 다시 넣지 않는다
    accounts._state["first"] = False
    monkeypatch.setattr(config, "USERS", {"another": "pw"})
    accounts.ensure_first()
    assert accounts.count() == 1 and store.user_by_login("another") is None


def test_login_session_survives_restart():
    uid = accounts.set_password("kim", "correct-horse")
    assert accounts.login("kim", "wrong") is None and accounts.login("nobody", "correct-horse") is None
    sid = accounts.login("kim", "correct-horse")
    accounts._state["first"] = False                      # 서버를 다시 켠 것처럼 메모리를 비워도 세션은 DB에 남는다
    assert accounts.session_user(sid) == accounts.Account(uid, "kim")
    with store.engine().connect() as c:
        saved = c.execute(store.sessions.select()).mappings().one()
    assert saved["sid_hash"] != sid and len(saved["sid_hash"]) == 64      # 쿠키 값은 해시로만 둔다
    assert accounts.session_user("made-up") is None and accounts.session_user(None) is None
    accounts.logout(sid)
    assert accounts.session_user(sid) is None


def test_expired_session_and_blocked_account():
    uid = accounts.set_password("kim", "correct-horse")
    sid = accounts.login("kim", "correct-horse")
    with store.engine().begin() as c:
        c.execute(store.sessions.update().values(expires_at=store.now() - datetime.timedelta(seconds=1)))
    assert accounts.session_user(sid) is None
    sid, t = accounts.login("kim", "correct-horse"), _grant(uid)
    assert accounts.session_user(sid) and connect.token_info(t["access"], "access")
    with store.engine().begin() as c:
        c.execute(store.users.update().where(store.users.c.id == uid).values(active=False))
    assert accounts.session_user(sid) is None and accounts.login("kim", "correct-horse") is None
    assert connect.token_info(t["access"], "access") is None and connect.renew(t["refresh"]) is None       # 막힌 계정은 AI 도구 연결도 막힌다


def test_password_change_keeps_account():
    uid = accounts.set_password("kim", "first-password")
    assert accounts.set_password("kim", "second-password") == uid and accounts.count() == 1
    assert accounts.login("kim", "first-password") is None and accounts.login("kim", "second-password")


def _grant(uid, name="Claude Code"):
    """등록부터 허용, 토큰까지 한 번에."""
    cid = "c-" + name + str(uid) + str(len(connect.connections(uid)))
    connect.save_client(cid, name, "{}")
    req = connect.open_request(cid, {"redirect_uri": "http://localhost:1/cb?x=1", "state": "st", "scopes": None})
    back = connect.decide(req, uid, True)
    assert back.startswith("http://localhost:1/cb?x=1&code=") and back.endswith("&state=st")
    return connect.use_code(back.split("code=")[1].split("&")[0])


def test_connection_tokens_are_hashed_and_expire():
    a, b = accounts.set_password("a", "password-a"), accounts.set_password("b", "password-b")
    ta, tb = _grant(a), _grant(b, "Claude")
    assert connect.token_info(ta["access"], "access")["login_id"] == "a" and connect.token_info(tb["access"], "access")["login_id"] == "b"
    assert connect.token_info(ta["access"], "refresh") is None and connect.token_info("", "access") is None and connect.token_info(None, "access") is None
    with store.engine().connect() as c:
        saved = [r for row in c.execute(store.oauth_tokens.select()) for r in row if isinstance(r, str)]
    assert not any(t in saved for t in (ta["access"], ta["refresh"], tb["access"], tb["refresh"]))       # 토큰 값은 해시만 남는다
    assert [x["client"] for x in connect.connections(a)] == ["Claude Code"] and [x["client"] for x in connect.connections(b)] == ["Claude"]
    # 조회용 토큰은 기간이 지나면 막히고, 다시 받으면 처음 허용한 때는 그대로다
    since = connect.connections(a)[0]["since"]
    with store.engine().begin() as c:
        c.execute(store.oauth_tokens.update().where(store.oauth_tokens.c.kind == "access").values(expires_at=store.now() - datetime.timedelta(seconds=1)))
    assert connect.token_info(ta["access"], "access") is None
    new = connect.renew(ta["refresh"])
    assert connect.token_info(new["access"], "access")["login_id"] == "a" and connect.renew(ta["refresh"]) is None
    assert connect.connections(a)[0]["since"] == since and len(connect.connections(a)) == 1
    assert connect.disconnect(b, connect.connections(a)[0]["id"]) is False and connect.disconnect(a, connect.connections(a)[0]["id"]) is True
    assert connect.token_info(new["access"], "access") is None and connect.connections(a) == []


def test_connection_request_expires_and_is_single_use():
    uid = accounts.set_password("kim", "correct-horse")
    connect.save_client("c1", "Claude Code", "{}")
    req = connect.open_request("c1", {"redirect_uri": "http://localhost:1/cb", "state": None, "scopes": None})
    assert connect.request_info(req) == {"client": "Claude Code", "back": "localhost:1"} and connect.request_info("") is None
    back = connect.decide(req, uid, True)
    code = back.split("code=")[1]
    assert "state" not in back and connect.request_info(req) is None and connect.decide(req, uid, True) is None
    assert connect.code_info("c1", code)["user_id"] == uid and connect.code_info("다른도구", code) is None
    assert connect.use_code(code) and connect.use_code(code) is None
    late = connect.open_request("c1", {"redirect_uri": "http://localhost:1/cb", "state": None, "scopes": None})
    with store.engine().begin() as c:
        c.execute(store.oauth_codes.update().values(expires_at=store.now() - datetime.timedelta(seconds=1)))
    assert connect.request_info(late) is None and connect.decide(late, uid, True) is None


def test_criteria_history_and_reload(tmp_path, monkeypatch):
    first = criteria.load()
    assert store.latest_criteria() is None                 # 저장한 적 없으면 처음 값(criteria.json)
    uid = accounts.set_password("kim", "correct-horse")
    changed = criteria.merge({"items": [{"key": "auto_acc", "caution": 3, "danger": 9}]})
    criteria.save(changed, uid)
    criteria._state["crit"] = None                         # 서버를 다시 켠 것처럼
    assert criteria.find("auto_acc")["danger"] == 9 and first != criteria.load()
    criteria.save(criteria.merge({"overlap": 3}), uid)
    with store.engine().connect() as c:
        rows = c.execute(store.criteria_versions.select().order_by(store.criteria_versions.c.id)).mappings().all()
    assert len(rows) == 2 and json.loads(rows[0]["body"])["overlap"] == first["overlap"] and json.loads(rows[1]["body"])["overlap"] == 3


def test_old_criteria_file_moves_in(tmp_path, monkeypatch):
    old = json.loads(config.CRITERIA_DEFAULT.read_text(encoding="utf-8"))
    old["overlap"] = 5
    f = tmp_path / "criteria.json"
    f.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(config, "CRITERIA_OLD", f)
    assert criteria.load()["overlap"] == 5 and json.loads(store.latest_criteria())["overlap"] == 5


def test_audit_recent_is_per_account_and_capped():
    a, b = accounts.set_password("a", "password-a"), accounts.set_password("b", "password-b")
    for n in range(35):
        audit.record("mcp", "get_factors", 9000000 + n, a)
    audit.record("web", "차주 조회", "9000001", a)
    audit.record("mcp", "get_criteria", "기준표", b)
    mine = audit.recent(a)
    assert len(mine) == 30 and mine[0]["id"] == "9000034" and all(r["tool"] == "get_factors" for r in mine)
    assert [r["tool"] for r in audit.recent(b)] == ["get_criteria"] and len(mine[0]["time"]) == len("12-09 15:20:31")


def test_wait_ready_retries(monkeypatch):
    import sqlalchemy as sa
    real, calls = store.engine, []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise sa.exc.OperationalError("connect", {}, Exception("아직 안 열림"))
        return real()
    monkeypatch.setattr(store, "engine", flaky)
    store.wait_ready(tries=5, gap=0)
    assert len(calls) == 3
    calls.clear()
    monkeypatch.setattr(store, "engine", lambda: (_ for _ in ()).throw(sa.exc.OperationalError("connect", {}, Exception("닫힘"))))
    with pytest.raises(sa.exc.OperationalError):
        store.wait_ready(tries=2, gap=0)
