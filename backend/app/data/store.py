"""서비스 DB 접근: 계정, 로그인 세션, AI 도구 연결, 기준값 이력, 조회 기록. 서버가 쓰는 자료의 SQL은 이 파일에만 둔다.

DATABASE_URL 이 있으면 Postgres, 없으면 data/service.db(SQLite)를 쓴다. 표는 처음 접속할 때 없으면 만든다.
조회용 DB(db.py, 읽기만)와는 다른 DB다. 시각은 모두 UTC 로 저장한다.
"""
import datetime
import threading
import time

import sqlalchemy as sa

from app import config

meta = sa.MetaData()

users = sa.Table(
    "users", meta,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("login_id", sa.String(64), nullable=False, unique=True),
    sa.Column("password_hash", sa.String(255), nullable=False),
    sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),   # false 면 로그인과 AI 도구 연결이 모두 막힌다
    sa.Column("created_at", sa.DateTime, nullable=False),
)
sessions = sa.Table(
    "sessions", meta,
    sa.Column("sid_hash", sa.String(64), primary_key=True),   # 쿠키 값의 해시. 쿠키 값 자체는 저장하지 않는다
    sa.Column("user_id", sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    sa.Column("created_at", sa.DateTime, nullable=False),
    sa.Column("expires_at", sa.DateTime, nullable=False),
)
oauth_clients = sa.Table(
    "oauth_clients", meta,   # 연결을 요청한 AI 도구. AI 도구가 스스로 등록한다
    sa.Column("client_id", sa.String(64), primary_key=True),
    sa.Column("name", sa.String(120), nullable=False),
    sa.Column("body", sa.Text, nullable=False),            # 등록 내용 전체(돌아갈 주소 등)
    sa.Column("created_at", sa.DateTime, nullable=False),
)
oauth_codes = sa.Table(
    "oauth_codes", meta,   # 연결 요청 한 건. 로그인한 사람이 허용하면 인증 코드가 붙고, 토큰으로 바꾸면 지운다
    sa.Column("id", sa.String(64), primary_key=True),      # 허용 화면 주소에 넣는 요청 번호
    sa.Column("code_hash", sa.String(64), unique=True),    # 허용 전에는 비어 있다
    sa.Column("client_id", sa.ForeignKey("oauth_clients.client_id", ondelete="CASCADE"), nullable=False),
    sa.Column("user_id", sa.ForeignKey("users.id", ondelete="CASCADE")),
    sa.Column("body", sa.Text, nullable=False),            # 요청 내용(돌아갈 주소, 확인 값 등)
    sa.Column("expires_at", sa.DateTime, nullable=False),
)
oauth_tokens = sa.Table(
    "oauth_tokens", meta,   # AI 도구가 /mcp 에 들고 오는 토큰. 값은 해시만 저장한다
    sa.Column("token_hash", sa.String(64), primary_key=True),
    sa.Column("kind", sa.String(8), nullable=False),       # access(조회용, 짧게) 또는 refresh(다시 받기용, 길게)
    sa.Column("grant_id", sa.String(32), nullable=False, index=True),   # 허용 한 번에 나온 묶음. 연결 해제는 묶음째 지운다
    sa.Column("client_id", sa.ForeignKey("oauth_clients.client_id", ondelete="CASCADE"), nullable=False),
    sa.Column("user_id", sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    sa.Column("scope", sa.String(255), nullable=False, server_default=""),
    sa.Column("granted_at", sa.DateTime, nullable=False),  # 처음 허용한 때. 토큰을 다시 받아도 그대로다
    sa.Column("expires_at", sa.DateTime, nullable=False),
)
criteria_versions = sa.Table(
    "criteria_versions", meta,   # 저장할 때마다 한 줄. 번호가 가장 큰 줄이 지금 기준표다
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("body", sa.Text, nullable=False),
    sa.Column("user_id", sa.ForeignKey("users.id", ondelete="SET NULL")),
    sa.Column("created_at", sa.DateTime, nullable=False),
)
access_log = sa.Table(
    "access_log", meta,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("at", sa.DateTime, nullable=False, index=True),
    sa.Column("user_id", sa.ForeignKey("users.id", ondelete="SET NULL")),
    sa.Column("channel", sa.String(8), nullable=False),    # web(화면) 또는 mcp(AI 도구)
    sa.Column("action", sa.String(64), nullable=False),    # 화면 동작 이름 또는 도구 이름
    sa.Column("target", sa.String(64), nullable=False),    # 차주번호 등
)

_engine = None
_lock = threading.Lock()


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def engine():
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                lite = config.SERVICE_DB.startswith("sqlite")
                if lite:
                    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
                e = sa.create_engine(config.SERVICE_DB, pool_pre_ping=True, connect_args={"check_same_thread": False} if lite else {})
                if lite:   # SQLite 는 켜 줘야 계정을 지울 때 딸린 줄이 같이 정리된다
                    sa.event.listen(e, "connect", lambda con, _: con.execute("PRAGMA foreign_keys=ON"))
                meta.create_all(e)
                sa.Table("mcp_keys", sa.MetaData()).drop(e, checkfirst=True)   # 로그인 연결로 바꾸기 전의 연결 키 표
                _engine = e
    return _engine


def wait_ready(tries=10, gap=2.0):
    """서비스 DB에 접속될 때까지 기다린다. 배포 직후에는 DB 쪽 접속이 몇 초 늦게 열릴 수 있다."""
    for n in range(tries):
        try:
            with engine().connect():
                return
        except sa.exc.OperationalError:
            if n == tries - 1:
                raise
            time.sleep(gap)


def _one(query):
    with engine().connect() as c:
        row = c.execute(query).mappings().first()
    return dict(row) if row else None


# 계정

def user_count():
    with engine().connect() as c:
        return c.execute(sa.select(sa.func.count()).select_from(users)).scalar_one()


def user_by_login(login_id):
    return _one(sa.select(users).where(users.c.login_id == login_id))


def save_user(login_id, password_hash):
    """계정을 넣는다. 이미 있으면 비밀번호만 바꾼다. 계정 번호를 돌려준다."""
    with engine().begin() as c:
        uid = c.execute(sa.select(users.c.id).where(users.c.login_id == login_id)).scalar()
        if uid is None:
            return c.execute(sa.insert(users).values(login_id=login_id, password_hash=password_hash, created_at=now())).inserted_primary_key[0]
        c.execute(sa.update(users).where(users.c.id == uid).values(password_hash=password_hash))
        return uid


# 로그인 세션

def add_session(sid_hash, user_id, expires_at):
    with engine().begin() as c:
        c.execute(sa.delete(sessions).where(sessions.c.expires_at < now()))   # 지난 세션은 로그인할 때 치운다
        c.execute(sa.insert(sessions).values(sid_hash=sid_hash, user_id=user_id, created_at=now(), expires_at=expires_at))


def session_user(sid_hash):
    """세션의 계정(id, login_id). 기간이 지났거나 막힌 계정이면 None."""
    return _one(sa.select(users.c.id, users.c.login_id).join(sessions, sessions.c.user_id == users.c.id)
                .where(sessions.c.sid_hash == sid_hash, sessions.c.expires_at > now(), users.c.active))


def drop_session(sid_hash):
    with engine().begin() as c:
        c.execute(sa.delete(sessions).where(sessions.c.sid_hash == sid_hash))


# AI 도구 연결

def save_client(client_id, name, body):
    with engine().begin() as c:
        c.execute(sa.insert(oauth_clients).values(client_id=client_id, name=name, body=body, created_at=now()))


def client(client_id):
    return _one(sa.select(oauth_clients).where(oauth_clients.c.client_id == client_id))


def add_request(req_id, client_id, body, expires_at):
    with engine().begin() as c:
        c.execute(sa.delete(oauth_codes).where(oauth_codes.c.expires_at < now()))   # 지난 요청은 새 요청이 올 때 치운다
        c.execute(sa.insert(oauth_codes).values(id=req_id, client_id=client_id, body=body, expires_at=expires_at))


def open_request(req_id):
    """아직 허용하지 않은 연결 요청과 그 AI 도구 이름. 기간이 지났으면 None."""
    return _one(sa.select(oauth_codes.c.body, oauth_clients.c.name).join(oauth_clients)
                .where(oauth_codes.c.id == req_id, oauth_codes.c.code_hash.is_(None), oauth_codes.c.expires_at > now()))


def approve_request(req_id, user_id, code_hash, expires_at):
    """요청에 계정과 인증 코드를 붙인다. 이미 처리됐거나 기간이 지났으면 False."""
    with engine().begin() as c:
        done = c.execute(sa.update(oauth_codes).where(oauth_codes.c.id == req_id, oauth_codes.c.code_hash.is_(None), oauth_codes.c.expires_at > now())
                         .values(user_id=user_id, code_hash=code_hash, expires_at=expires_at))
        return done.rowcount == 1


def drop_request(req_id):
    with engine().begin() as c:
        c.execute(sa.delete(oauth_codes).where(oauth_codes.c.id == req_id, oauth_codes.c.code_hash.is_(None)))


def code(code_hash, client_id):
    return _one(sa.select(oauth_codes).where(oauth_codes.c.code_hash == code_hash, oauth_codes.c.client_id == client_id))


def take_code(code_hash):
    """인증 코드를 꺼내며 지운다. 한 번만 쓸 수 있다."""
    with engine().begin() as c:
        row = c.execute(sa.select(oauth_codes).where(oauth_codes.c.code_hash == code_hash, oauth_codes.c.expires_at > now())).mappings().first()
        if not row or c.execute(sa.delete(oauth_codes).where(oauth_codes.c.code_hash == code_hash)).rowcount != 1:
            return None
        return dict(row)


def put_tokens(rows, spent=None):
    """토큰 줄을 넣는다. spent(다 쓴 다시 받기용 토큰의 해시)를 주면 그 토큰이 든 묶음의 옛 토큰을 지우고 넣는다.
    그 토큰이 이미 쓰였으면 넣지 않고 False."""
    with engine().begin() as c:
        c.execute(sa.delete(oauth_tokens).where(oauth_tokens.c.expires_at < now()))
        if spent:
            if c.execute(sa.delete(oauth_tokens).where(oauth_tokens.c.token_hash == spent, oauth_tokens.c.kind == "refresh")).rowcount != 1:
                return False
            c.execute(sa.delete(oauth_tokens).where(oauth_tokens.c.grant_id == rows[0]["grant_id"]))
        c.execute(sa.insert(oauth_tokens), rows)
        return True


def token(token_hash, kind):
    """살아 있는 토큰과 그 계정. 기간이 지났거나 막힌 계정이면 None."""
    return _one(sa.select(oauth_tokens, users.c.login_id).join(users, users.c.id == oauth_tokens.c.user_id)
                .where(oauth_tokens.c.token_hash == token_hash, oauth_tokens.c.kind == kind, oauth_tokens.c.expires_at > now(), users.c.active))


def drop_grant(grant_id, user_id=None):
    """연결 하나를 끊는다. user_id 를 주면 그 계정의 연결일 때만 끊는다."""
    q = sa.delete(oauth_tokens).where(oauth_tokens.c.grant_id == grant_id)
    with engine().begin() as c:
        return c.execute(q.where(oauth_tokens.c.user_id == user_id) if user_id is not None else q).rowcount > 0


def grants(user_id):
    """계정에 연결된 AI 도구. 다시 받기용 토큰이 살아 있는 묶음만 센다."""
    with engine().connect() as c:
        rows = c.execute(sa.select(oauth_tokens.c.grant_id, oauth_tokens.c.granted_at, oauth_clients.c.name).join(oauth_clients)
                         .where(oauth_tokens.c.user_id == user_id, oauth_tokens.c.kind == "refresh", oauth_tokens.c.expires_at > now())
                         .order_by(oauth_tokens.c.granted_at.desc())).mappings().all()
    return [dict(r) for r in rows]


# 기준값

def latest_criteria():
    with engine().connect() as c:
        return c.execute(sa.select(criteria_versions.c.body).order_by(criteria_versions.c.id.desc()).limit(1)).scalar()


def add_criteria(body, user_id=None):
    with engine().begin() as c:
        c.execute(sa.insert(criteria_versions).values(body=body, user_id=user_id, created_at=now()))


# 조회 기록

def add_log(user_id, channel, action, target):
    with engine().begin() as c:
        c.execute(sa.insert(access_log).values(at=now(), user_id=user_id, channel=channel, action=action, target=target))


def recent_logs(user_id, channel, limit):
    with engine().connect() as c:
        rows = c.execute(sa.select(access_log.c.at, access_log.c.action, access_log.c.target)
                         .where(access_log.c.user_id == user_id, access_log.c.channel == channel)
                         .order_by(access_log.c.id.desc()).limit(limit)).mappings().all()
    return [dict(r) for r in rows]
