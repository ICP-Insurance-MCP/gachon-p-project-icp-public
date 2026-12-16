"""조회 기록: 누가, 언제, 화면(web)이나 AI 도구(mcp)로, 무엇을 봤는지."""
import datetime

from app.data import store


def record(channel, action, target, user_id=None):
    store.add_log(user_id, channel, action, str(target))


def recent(user_id, channel="mcp", limit=30):
    """최근 기록. 시각은 서버 시간대로 바꿔 '월-일 시:분:초'로 준다."""
    local = lambda at: at.replace(tzinfo=datetime.timezone.utc).astimezone().strftime("%m-%d %H:%M:%S")
    return [{"time": local(r["at"]), "tool": r["action"], "id": r["target"]} for r in store.recent_logs(user_id, channel, limit)]
