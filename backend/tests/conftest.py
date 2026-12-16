"""조회용 DB(data/app.db)가 있어야 도는 테스트는 need_db 로 표시한다.

서비스 DB는 빈 임시 SQLite 로 시작한다. ICP_TEST_DATABASE_URL 을 주면 그 DB(예: 로컬 Postgres)로 돌리며,
시작할 때 그 DB의 표를 지우고 다시 만든다. 쓰는 DB의 주소를 여기에 주지 않는다.
"""
import os
import tempfile

os.environ["DATABASE_URL"] = os.environ.get("ICP_TEST_DATABASE_URL") or f"sqlite:///{tempfile.mkdtemp()}/service.db"
for name in ("ICP_USER", "ICP_PASSWORD", "ICP_DATA_DIR"):   # 첫 계정은 test / test
    os.environ.pop(name, None)

import pytest  # noqa: E402

from app import config  # noqa: E402
from app.data import store  # noqa: E402
from app.domain import accounts, criteria  # noqa: E402

need_db = pytest.mark.skipif(not config.DB.exists(), reason="data/app.db 없음 (scripts.build_db 먼저)")


def wipe():
    """서비스 DB를 비우고, 메모리에 둔 기준표와 첫 계정 표시도 처음으로 돌린다."""
    with store.engine().begin() as c:
        for t in reversed(store.meta.sorted_tables):
            c.execute(t.delete())
    accounts._state["first"] = False
    criteria._state.update(crit=None, version=criteria._state["version"] + 1)


@pytest.fixture(scope="session", autouse=True)
def fresh_service_db():
    store.meta.drop_all(store.engine())
    store.meta.create_all(store.engine())
    yield
