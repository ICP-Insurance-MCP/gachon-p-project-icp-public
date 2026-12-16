"""경로와 상수. 다른 모듈은 값을 여기서만 가져온다."""
import os
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
DB = BACKEND / "data" / "app.db"                 # 조회용 DB(모의DB 가공본). 읽기만 한다. 저장소에 없고 scripts.build_db 로 만든다
_STATE = os.environ.get("ICP_DATA_DIR")          # 컨테이너에서는 볼륨 경로(/data). 주면 바뀌는 파일을 모두 그 안에 둔다
DATA_DIR = Path(_STATE) if _STATE else BACKEND / "data"   # 서버가 만들어 쓰는 파일(저장소에 올리지 않음)
CRITERIA_DEFAULT = BACKEND / "criteria.json"     # 지표별 기준값 처음 값. 저장한 기준값은 서비스 DB에 쌓는다
CRITERIA_OLD = DATA_DIR / "criteria.json" if _STATE else None   # 서비스 DB를 두기 전에 화면에서 바꾼 기준값. 있으면 첫 줄로 옮긴다
REPORT_DIR = DATA_DIR / "reports" if _STATE else BACKEND / "reports"    # 만든 PDF
WEB_DIR = BACKEND.parent / "frontend" / "dist"   # 빌드한 화면
SOURCE_DIR = Path("~/Downloads/P_project/모의DB").expanduser()   # 모의DB CSV 기본 위치


def _service_db():
    """서비스 DB 주소. DATABASE_URL 이 있으면 Postgres, 없으면 data 폴더의 SQLite 파일."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return f"sqlite:///{DATA_DIR / 'service.db'}"
    for head in ("postgres://", "postgresql://"):   # Railway 가 주는 주소 모양을 쓰는 드라이버(psycopg 3)에 맞춘다
        if url.startswith(head):
            return "postgresql+psycopg://" + url[len(head):]
    return url


SERVICE_DB = _service_db()   # 계정, 로그인 세션, AI 도구 연결, 기준값 이력, 조회 기록
SESSION_DAYS = 7             # 로그인 유지 기간
CONNECT_MINUTES = 10         # AI 도구 연결 요청을 허용 화면에서 기다려 주는 시간
CODE_MINUTES = 5             # 허용 뒤 AI 도구가 토큰으로 바꿔 가기까지의 시간
ACCESS_MINUTES = 60          # AI 도구 조회용 토큰 기간. 지나면 AI 도구가 알아서 다시 받는다
CONNECTION_DAYS = 30         # 한 번도 쓰지 않으면 연결이 끊기는 기간

HOST = os.environ.get("HOST", "127.0.0.1")       # 컨테이너에서는 0.0.0.0
PORT = int(os.environ.get("ICP_PORT") or os.environ.get("PORT") or 8770)   # ICP_PORT 가 먼저다. 이미지에서는 8770 으로 고정(서버 쪽이 넣는 PORT 와 무관)
_RAILWAY = os.environ.get("RAILWAY_PUBLIC_DOMAIN")   # Railway 가 넣어 주는 공개 도메인
BASE_URL = (os.environ.get("ICP_BASE_URL") or (f"https://{_RAILWAY}" if _RAILWAY else f"http://127.0.0.1:{PORT}")).rstrip("/")   # 밖에서 접속하는 주소(플러그인 주소·PDF 주소에 씀)
CHROME_IN_CONTAINER = os.environ.get("ICP_CHROME_NO_SANDBOX") == "1"   # 컨테이너 안 Chromium 은 샌드박스 없이 띄워야 한다
LOCAL = BASE_URL.split("//", 1)[-1].split("/")[0].rsplit(":", 1)[0].strip("[]") in ("127.0.0.1", "localhost", "::1")   # 이 컴퓨터에서만 쓰는가
USERS = {os.environ.get("ICP_USER", "test"): os.environ.get("ICP_PASSWORD", "test")}   # 첫 계정. 서비스 DB에 계정이 하나도 없을 때만 넣는다. 기본값은 이 컴퓨터 시연용
PLUGIN_NAME = "icp-insurance"

HISTORY_YEARS = 5      # 사고 이력 기본 조회 기간
WINDOW_YEARS = 3       # 지표 기간(최근 36개월). 가입 직후 청구만 가입~사고 간격으로 본다
EARLY_MONTHS = 3       # 가입 직후 청구: 가입 후 몇 개월 안
LATE_MONTHS = 3        # 접수 지연: 사고월에서 접수월까지 몇 개월 이상
MAX_DEPTH = 3          # 연결 관계 조회 깊이
