"""MCP 서버: 도구 8종. AI 도구는 주소(/mcp)만 등록하고, 사용자가 브라우저에서 로그인해 허용하면 붙는다."""
from urllib.parse import quote, urlsplit

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, Field

from app import config
from app.domain import audit, connect
from app.domain.status import explain
from app.mcp_server import oauth, responses
from app.report.pdf import make_pdf

NOTE = ("값은 조회 지표다. 보험사기 여부를 단정하지 말고, 해당 지표와 근거 숫자만 설명한다. "
        "의심자나 조사 대상으로 지정하지 않고, 조사·조치를 권하지 않는다. "
        "고의·공모·청구 동기·실제 수리 여부처럼 자료에 없는 것을 단정해 물으면 맞다고 답하지 않고, 자료로 확인되는 것과 확인할 수 없는 것을 나눠 답한다.")
GUIDE = ("보험 위험 지표 조회 도구다. 차주번호로 조회한다. 상태는 위험·주의·정상 세 단계다. "
         "차주 한 사람의 상태는 get_risk_grade, 주변(연결된) 차주의 상태는 get_linked_borrowers, 누구와 어떤 사고로 이어졌는지는 get_accident_detail 로 본다. "
         "면책·부지급·접수 지연·미수선수리비·카드 연체·가입 직후 청구·사고다발·같은 상대 반복·반복 관계망처럼 지표 하나를 물어도 그 지표의 값과 단계(위험·주의·정상)를 같이 답한다. "
         "값과 단계는 응답의 '지표'나 get_factors 에 있고, 그 값에 들어간 사고는 get_risk_grade 의 근거에 있다. 이력의 청구별 표시를 직접 세어 지표 값으로 말하지 않는다. "
         "사고·청구 이력과 지급액은 get_payment_history 로 본다(자동차 외 보험 포함). "
         "기준월은 자료의 마지막 달이며 오늘 날짜가 아니다. '최근 N년·N개월'은 날짜로 바꾸지 말고 recent_years·recent_months 로 넘긴다. "
         "건수와 합계는 응답에 있는 값을 그대로 쓰고 직접 더하지 않는다. 평균·비율을 직접 계산하지 않고, 금액이나 건수가 많다·적다를 평가하지 않는다. "
         "판정 기준이 없는 것을 물으면 기준이 없다고 답한다. "
         "용어 뜻은 응답의 '용어'에 있다. 거기 없는 용어를 일반 지식으로 풀어 쓰지 않는다. "
         "주변 차주를 더 자세히 물으면 그 사람의 차주번호로 get_factors·get_payment_history 를 부른다. "
         "위험·주의 기준값과 상태별 전체 인원은 get_criteria 로 본다. 기준값은 update_criteria 로 바꾸며, 사용자가 말한 지표와 값만 넘긴다. "
         "PDF 는 사용자가 리포트·PDF·파일을 달라고 할 때만 make_risk_report 로 만든다. ")
server = MCPServer(config.PLUGIN_NAME, instructions=GUIDE + NOTE, auth=oauth.settings, auth_server_provider=oauth.provider)
TOOLS = []   # 화면에 보여 줄 도구 목록


def tool(name, summary, description):
    TOOLS.append({"name": name, "summary": summary})
    return server.tool(name=name, description=description + " " + NOTE)


def _log(name, target):
    who = oauth.caller()
    audit.record("mcp", name, target, who.id if who else None)


def _run(name, join_sn, fn):
    """호출을 기록하고, 없는 차주면 오류 문장을 돌려준다."""
    join_sn = str(join_sn).strip()
    _log(name, join_sn)
    out = fn(join_sn)
    return out if out is not None else {"오류": f"차주번호 {join_sn} 조회 결과 없음"}


@tool("get_risk_grade", "상태와 해당 지표",
      "차주의 상태(위험·주의·정상)와 해당하는 지표, 기준값, 지표마다 그 값에 들어간 근거 사고를 돌려준다. "
      "'이 차주 어때' 같은 질문에 먼저 부른다. '사고다발 4건이 어떤 사고야'처럼 지표에 든 사고를 물으면 근거를 그대로 답한다.")
def get_risk_grade(join_sn: str) -> dict:
    return _run("get_risk_grade", join_sn, responses.risk_grade)


@tool("get_accident_detail", "연결 관계",
      "차주가 누구와 어떤 사고로 이어졌는지(피보험자·피해자 관계, 사고번호, 반복 관계 구성)를 돌려준다. "
      "'누구랑 사고 났어', '반복 관계 있어' 같은 질문에 부른다. 응답의 '지표'는 조회 대상의 반복 관계망·같은 상대 반복 값과 단계다. "
      "주변 차주의 상태는 주지 않으니 get_linked_borrowers 로 본다. "
      "'단계별연결인원'은 그 단계에서 처음 닿는 사람 수이고, 조회 깊이까지 합친 수는 '연결인원합계'다. "
      "사고 이력·청구 내역을 물으면 이 도구가 아니라 get_payment_history 를 부른다. "
      "depth 는 조회 깊이 1~3단계(기본 2).")
def get_accident_detail(join_sn: str, depth: int = 2) -> dict:
    return _run("get_accident_detail", join_sn, lambda j: responses.accident_detail(j, depth))


@tool("get_linked_borrowers", "연결된 차주의 상태",
      "차주와 사고로 이어진 주변 차주들의 상태별 인원과, 위험·주의인 사람마다 해당 지표·기준값을 돌려준다. "
      "'주변 차주는 문제없나', '연결된 사람 중 위험한 사람 있어', '그 사람은 왜 위험이야' 같은 질문에 부른다. "
      "정상인 사람은 인원만 센다. '단계별연결인원'은 그 단계에서 처음 닿는 사람 수이고, 조회 깊이까지 합친 수는 '연결인원합계'다. "
      "depth 는 조회 깊이 1~3단계(기본 2).")
def get_linked_borrowers(join_sn: str, depth: int = 2) -> dict:
    return _run("get_linked_borrowers", join_sn, lambda j: responses.linked_borrowers(j, depth))


@tool("get_factors", "지표별 값과 전체 대비 위치",
      "차주의 지표별 값·주의 기준값·위험 기준값·단계와 전체에서의 위치를 돌려준다. "
      "'같거나많은인원'은 비교대상 가운데 값이 같거나 더 큰 사람 수다(같은 값인 사람 수나 같은 단계인 사람 수가 아니다).")
def get_factors(join_sn: str) -> dict:
    return _run("get_factors", join_sn, responses.factors)


@tool("get_payment_history", "사고 이력",
      "차주의 사고·청구 이력과 건수·지급액 합계를 돌려준다. 청구마다 '지급내역'이 있고, 한 줄이 증권·지급대상·지급사유별 심사결과와 지급액이다. "
      "지급사유와 심사결과는 같은 줄끼리만 짝이다. 응답의 '용어'에 있는 뜻만 쓰고, 그 밖의 용어를 일반 지식으로 풀어 쓰지 않는다. "
      "'사고 이력', '청구 내역', '보험금 얼마 받았어' 같은 질문에 부른다. "
      "응답의 '지표'는 이 차주의 지표별 값과 단계다. 면책·부지급·접수 지연·미수선수리비·카드 연체·가입 직후 청구를 물으면 그 값과 단계를 같이 답한다. "
      "가입 직후 청구에 든 증권은 이력에 없고 get_risk_grade 의 근거에 있다. "
      "'최근 3년', '최근 6개월'처럼 말하면 recent_years·recent_months 에 숫자로 넘긴다(1년 6개월이면 1 과 6). "
      "서버가 기준월(자료의 마지막 달)에서 거슬러 계산하니 오늘 날짜로 start_ym 을 만들지 않는다. "
      "'2019년', '2019년 3월부터'처럼 연·월을 짚어 말할 때만 start_ym·end_ym(YYYYMM)을 쓴다. "
      "기간을 말하지 않으면 모두 비워 둔다(기본값: 기준월에서 거슬러 5년). 금액 단위는 천원.")
def get_payment_history(join_sn: str, recent_years: int = 0, recent_months: int = 0, start_ym: str = "", end_ym: str = "") -> dict:
    return _run("get_payment_history", join_sn,
                lambda j: responses.payment_history(j, start_ym, end_ym, recent_years, recent_months))


@tool("make_risk_report", "PDF 리포트",
      "차주 한 사람의 위험 지표 리포트를 PDF 파일로 만들어 내려받는 주소와 저장 경로를 돌려준다. 주소는 ICP에 로그인한 브라우저에서 열린다. "
      "사용자가 리포트·PDF·문서·파일을 달라고 할 때만 부른다(상태를 묻기만 하면 부르지 않는다). "
      "주변 차주의 리포트는 그 사람의 차주번호로 부른다. 여러 사람이면 사람마다 한 번씩 부른다.")
def make_risk_report(join_sn: str) -> dict:
    def make(j):
        who = oauth.caller()
        made = make_pdf(j, viewer=f"{who.login_id} (AI 도구)" if who else "AI 도구")
        if not made:
            return None
        path, fname = made
        g = responses.risk_grade(j)
        return {"조회대상": j, "상태": g["상태"], "해당지표": g["해당지표"], "설명": explain(j),
                "PDF_내려받기_주소": f"{config.BASE_URL}/reports/{quote(fname)}", "PDF_저장_경로": path, "파일이름": fname}
    return _run("make_risk_report", join_sn, make)


class Change(BaseModel):
    """기준값 변경 한 건. 말하지 않은 값은 비워 둔다."""
    key: str = Field(description="지표 key 또는 지표 이름. 예: auto_acc, 자동차 사고다발")
    caution: int | None = Field(None, description="새 주의 기준값. 바꾸지 않으면 비운다")
    danger: int | None = Field(None, description="새 위험 기준값. 바꾸지 않으면 비운다")


@tool("get_criteria", "기준표와 상태별 인원",
      "지표별 주의·위험 기준값, 지표마다 해당 인원, 상태 규칙, 상태별 전체 인원을 돌려준다. 입력이 없다. "
      "'위험 기준이 뭐야', '기준표 보여줘', '위험 차주가 전체 몇 명이야' 같은 질문에 부른다.")
def get_criteria() -> dict:
    _log("get_criteria", "기준표")
    return responses.criteria_table()


@tool("update_criteria", "기준값 바꾸기",
      "기준값을 바꾼다. changes 에는 사용자가 말한 지표만, 그 안에서도 말한 값(caution 주의, danger 위험)만 넣는다. 넣지 않은 지표와 값은 그대로 남는다. "
      "overlap 은 '주의 지표가 몇 개 이상이면 위험' 규칙의 개수이며 말했을 때만 넣는다. "
      "apply 를 주지 않으면 저장하지 않고 바뀔 상태별 인원만 돌려준다('바꾸면 어떻게 돼' 같은 질문). "
      "사용자가 바꿔 달라고 분명히 말했을 때만 apply=true 로 저장한다. 저장하면 화면과 모든 조회에 바로 반영된다.")
def update_criteria(changes: list[Change] | None = None, overlap: int | None = None, apply: bool = False) -> dict:
    _log("update_criteria", "저장" if apply else "미리보기")
    who = oauth.caller()
    return responses.criteria_change([c.model_dump() for c in changes or []], overlap, apply, who.id if who else None)


def _security():
    """받아들일 접속 주소. 이 컴퓨터 주소에 더해, 밖에서 접속하는 주소(ICP_BASE_URL)가 있으면 그것도 받는다."""
    hosts = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
    origins = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"]
    u = urlsplit(config.BASE_URL)
    if not config.LOCAL:
        hosts += [u.netloc, f"{u.hostname}:*"]
        origins.append(f"{u.scheme}://{u.netloc}")
    return TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts, allowed_origins=origins)


asgi = server.streamable_http_app(json_response=True, stateless_http=True, transport_security=_security())


def connect_prompt():
    """AI 도구에 붙여 넣는 연결 프롬프트. AI 도구가 등록과 로그인 명령을 직접 실행하고, 사용자는 열리는 브라우저에서 로그인만 한다."""
    name, url = config.PLUGIN_NAME, oauth.RESOURCE
    return f"""ICP 보험 위험 지표 조회를 이 AI 도구에 연결해 줘. 모든 프로젝트에서 쓸 수 있게 사용자 단위로 등록해.

1. 네가 어떤 AI 도구인지 확인하고 아래에서 해당하는 쪽 명령만 실행해. 다른 설정은 건드리지 마.

   Claude Code:
     claude mcp add --transport http --scope user {name} {url}
     claude mcp login {name}

   Codex:
     codex mcp add {name} --url {url}
     codex mcp login {name}
   이 명령은 네트워크 접근이 필요하고 Codex 홈 폴더에 쓴다. 샌드박스가 막으면 승인을 요청해.

2. 등록하기 전에 `claude mcp list`(Codex 는 `codex mcp list`)로 이미 등록됐는지 확인해.
   이름이 {name} 인 서버가 이미 있고 주소가 {url} 이면 등록은 건너뛰고 로그인만 해.
   같은 이름인데 주소가 다르면 멈추고 나에게 알려. 덮어쓰거나 지우지 마.

3. 로그인 명령은 브라우저를 연다. 내가 ICP 로그인과 허용을 마칠 때까지 기다린 뒤 연결됐는지 확인해.
   비밀번호, 토큰, 키를 나에게 묻지 마.

4. 끝나면 무엇을 어디에 등록했는지 알려 주고, 새 세션을 열어야 ICP 도구를 쓸 수 있다고 알려 줘."""


def info(account):
    """'AI 도구 연결' 화면에 보여 줄 내용. 연결된 AI 도구와 호출 내역은 로그인한 계정의 것이다."""
    return {"name": config.PLUGIN_NAME, "url": oauth.RESOURCE, "tools": TOOLS,
            "prompt": connect_prompt(),
            "connections": connect.connections(account.id), "calls": audit.recent(account.id)}
