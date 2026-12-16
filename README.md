# ICP · 보험 위험 지표 통합조회 (모의DB 기준)

차주번호로 위험 지표, 연결 관계, 사고 이력을 조회하고, 같은 값을 AI 도구(MCP)와 PDF 리포트로 내보낸다.
화면 구성은 Claude Design 와이어프레임(로그인 → 검색 → 기준별 데이터 → 연결 관계 → PDF · AI 도구)을 따른다.

## 구성

백엔드와 프런트는 폴더가 나뉘어 있고 `/api` 요청으로만 이어진다. 실행할 때는 백엔드가 빌드한 화면을 같이 내보내 서버 하나로 뜬다.

```
backend/
  app/
    main.py          앱 조립과 실행 (/api, /mcp, 화면을 한 주소로)
    config.py        경로, 포트, 기간 상수
    data/            db.py(조회용 DB), store.py(서비스 DB), codes.py(코드표). SQL은 이 폴더에만
    domain/          계산: metrics(지표 값), status(상태 규칙), links·graph(연결 관계),
                     borrower(요약·상세·목록), evidence(근거 사고), history(사고 이력), criteria(기준표), period(기준월)
                     서비스: accounts(계정·로그인), connect(AI 도구 연결), audit(조회 기록)
    api/             화면용 조회 API: auth, borrowers, criteria, plugin, web(화면 내보내기)
    mcp_server/      AI 도구용: server(도구 8종), responses(응답 모양), oauth(로그인 연결)
    report/          PDF: pdf, charts
  scripts/           build_db(모의DB → 조회용 DB), loops(반복 관계 찾기), add_user(계정 넣기)
  tests/             반복 관계, 서비스 DB
  criteria.json      지표별 기준값 처음 값

frontend/src/
  api/               client(서버 호출), types
  pages/             화면별 조립: Login, Home, Borrower, Criteria, AiTools
  features/          borrower(차주 조회 구역들), graph(연결 관계 그래프), home, criteria, plugin
  components/        Header, Search, Status, Logo
  lib/               format, recent, clipboard, useDebounced
  styles/            tokens.css(색) + 영역별 CSS
```

의존 방향은 한쪽이다: `api`·`mcp_server`·`report` → `domain` → `data`. 화면, AI 도구, PDF가 같은 `domain` 계산을 쓰므로 숫자가 서로 어긋나지 않는다.

## 데이터

이 저장소에는 데이터가 없다. 조회용 DB(`backend/data/app.db`)는 한국신용정보원 모의DB를 가공한 것이라 올리지 않는다.
실행하려면 모의DB CSV(`SDB1_*.csv`)를 직접 받아 아래 1번으로 조회용 DB를 만든다. 만든 DB와 그 DB가 든 Docker 이미지는 공개된 곳에 올리지 않는다.

## 실행

필요한 것: Python 3.11 이상과 [uv](https://docs.astral.sh/uv/), Node 20 이상, PDF용 Chrome, 모의DB CSV 폴더.

```bash
# 1. 조회용 DB 만들기 → backend/data/app.db
cd backend
uv sync
uv run python -m scripts.build_db <모의DB 폴더>

# 2. 화면 빌드
cd ../frontend
npm install
npm run build

# 3. 서버 실행 → http://127.0.0.1:8770  (시연 계정 test / test)
cd ../backend
uv run python -m app.main
```

화면을 고치면서 볼 때는 서버를 켜 둔 채 `frontend`에서 `npm run dev` → http://127.0.0.1:5175

테스트: `backend`에서 `uv run pytest`. 모의DB의 값에 기대는 테스트(상태 규칙, 연결 관계, API)는 이 저장소에 넣지 않았다.
서비스 DB는 빈 임시 SQLite 로 돈다. Postgres 로 돌릴 때는 `ICP_TEST_DATABASE_URL=postgresql://... uv run pytest`. 시작할 때 그 DB의 표를 지우고 다시 만드니 쓰는 DB의 주소를 주지 않는다.

## Docker로 실행

Python·Node·Chrome 없이 Docker만으로 실행한다. 조회용 DB(`backend/data/app.db`)를 먼저 만들어 두어야 빌드된다. 이 파일은 이미지에 들어간다.

```bash
# icp 폴더에서
docker build -t icp .
docker run --rm -p 8770:8770 icp        # → http://127.0.0.1:8770  (test / test)
```

PDF와 서비스 DB 파일(`DATABASE_URL`을 주지 않았을 때)을 재시작 뒤에도 남기려면 `/data`에 볼륨을 붙인다: `-v icp-data:/data`

| 환경 변수 | 기본값(이미지) | 내용 |
|---|---|---|
| `ICP_BASE_URL` | `http://127.0.0.1:8770` | 밖에서 접속하는 주소. 플러그인 주소와 PDF 주소에 쓰고, MCP가 이 주소로 온 요청을 받게 한다. Railway에서는 공개 도메인(`RAILWAY_PUBLIC_DOMAIN`)을 자동으로 쓴다 |
| `DATABASE_URL` | 없음 | 서비스 DB(Postgres) 주소. 없으면 `ICP_DATA_DIR` 안의 SQLite 파일(`service.db`)을 쓴다 |
| `ICP_USER`, `ICP_PASSWORD` | `test`, `test` | 첫 계정. 서비스 DB에 계정이 하나도 없을 때만 넣는다. 밖에서 접속하는 주소로 처음 켤 때는 `ICP_PASSWORD`를 정해야 서버가 켜진다 |
| `ICP_DATA_DIR` | `/data` | PDF(`reports/`)와 SQLite 서비스 DB 파일을 두는 곳 |
| `ICP_PORT` | `8770` | 서버 포트. 서버 쪽이 `PORT`를 따로 넣어도 이 값으로 듣는다. 도메인의 대상 포트를 이 값에 맞춘다 |

## 배포 (Railway)

1. 조회용 DB가 들어 있는 비공개 저장소를 Railway에 연결한다(이 저장소에는 조회용 DB가 없어 그대로는 빌드되지 않는다). 루트의 `Dockerfile`로 빌드하고, `main`에 push할 때마다 다시 배포한다.
2. 서비스 Variables에 `ICP_USER`, `ICP_PASSWORD`를 넣는다(첫 계정).
3. 프로젝트에 PostgreSQL 서비스를 추가하고, 이 서비스 Variables에 `DATABASE_URL`을 그 DB의 주소로 넣는다(참조 값 `${{Postgres.DATABASE_URL}}`, `Postgres`는 DB 서비스 이름).
4. 서비스에 Volume을 만들어 `/data`에 붙인다(PDF 유지).
5. Settings → Networking에서 도메인을 만든다. 주소는 서버가 자동으로 읽는다.

`DATABASE_URL` 없이 쓰던 서버에 Postgres를 붙이면 계정이 빈 DB에서 다시 시작한다. 첫 계정은 환경 변수로 다시 만들어지고, `/data`의 예전 기준값 파일(`criteria.json`)이 있으면 처음 켤 때 그 값을 옮긴다. SQLite 서비스 DB(`service.db`)에 쌓인 조회 기록은 옮기지 않는다.

이미지에 조회용 DB가 들어 있으므로 이미지를 공개 저장소(Docker Hub 등)에 올리지 않는다.

## 서비스 데이터

서버가 쓰는 자료는 조회용 DB와 다른 서비스 DB에 둔다. 조회용 DB(`app.db`)는 읽기만 한다.

| 표 | 내용 |
|---|---|
| `users` | 계정. 비밀번호는 해시로 둔다. `active`가 false면 로그인과 AI 도구 연결이 모두 막힌다 |
| `sessions` | 로그인 세션(쿠키 값의 해시, 7일). 서버를 다시 띄워도 로그인이 유지된다 |
| `oauth_clients` | 연결을 요청한 AI 도구(이름, 돌아갈 주소). AI 도구가 스스로 등록한다 |
| `oauth_codes` | 연결 요청과 인증 코드. 허용 화면에서 10분, 허용 뒤 5분 안에 쓰이고 지워진다 |
| `oauth_tokens` | AI 도구의 토큰(값의 해시만). 조회용 1시간, 다시 받기용 30일. 계정과 연결(묶음)에 묶인다 |
| `criteria_versions` | 기준값. 저장할 때마다 한 줄씩 쌓이고 마지막 줄이 지금 기준표다. 누가 바꿨는지 남는다 |
| `access_log` | 조회 기록: 시각(UTC), 계정, 화면(web)·AI 도구(mcp), 동작, 차주번호 |

표는 서버가 처음 접속할 때 없으면 만든다. 연결 키 방식 때의 `mcp_keys` 표는 이때 지운다.

계정을 만드는 화면은 없다. 허용할 사람은 `backend`에서 명령으로 넣는다(같은 아이디면 비밀번호를 바꾼다).

```bash
uv run python -m scripts.add_user <아이디>
```

배포한 서버의 계정은 `DATABASE_URL`을 Postgres 서비스의 공개 접속 주소(`DATABASE_PUBLIC_URL`)로 두고 같은 명령을 실행한다. 이 주소는 DB 서비스의 Settings → Networking에서 Public Access를 켜야 생긴다. DB는 기본으로 프로젝트 안에서만 접속된다.

## 상태 규칙

- 지표 9개마다 주의 기준값과 위험 기준값이 있다. 값이 위험 기준값 이상이면 위험, 주의 기준값 이상이면 주의.
- 종합 상태는 지표별 상태 중 최고 단계. 주의 지표가 2개 이상이면 위험.
- 기준값의 처음 값은 `backend/criteria.json`에 있고 기준표 화면에서 바꾼다. 바꾼 값은 서비스 DB에 쌓인다. 화면에서는 적용 전에 인원 변동을 미리 본다.
- 조회 지표이며 보험사기 여부를 판단하지 않는다.

## 연결 관계

- 선은 자동차 사고의 피보험자 → 피해자에서만 생긴다.
- N단계 안의 사람을 모은 뒤 그 사람들 사이의 관계를 전부 보여 준다.
- 반복 관계: 같은 사람들이 다른 사고로 다시 만난 묶음. 묶음마다 따로 세고, 2명이면 같은 상대 반복, 3명 이상이면 순환.
- 조회용 DB에는 합성 여부를 적는 칸(`person.synthetic`, `claim.synthetic`, `edge.synthetic`)이 있다. 화면·PDF·AI 도구 응답에는 표시하지 않는다. 합성 사례를 넣는 스크립트는 이 저장소에 없다.

## AI 도구 연결 (MCP)

- AI 도구 연결 화면에서 프롬프트를 복사해 Claude Code나 Codex에 붙여 넣는다. AI가 등록과 로그인 명령을 실행하고, 열리는 브라우저에서 ICP에 로그인해 허용하면 연결된다(OAuth 2.1, PKCE). 새 세션부터 도구를 쓸 수 있다.
- 프롬프트가 시키는 명령(Claude Code 기준). Codex는 `codex mcp add icp-insurance --url <주소>`, `codex mcp login icp-insurance`.

  ```bash
  claude mcp add --transport http --scope user icp-insurance http://127.0.0.1:8770/mcp
  claude mcp login icp-insurance
  ```
- 순서: AI 도구가 `/mcp`에서 401과 안내 주소를 받는다 → `/.well-known/...`에서 로그인할 곳을 찾는다 → `/register`로 스스로 등록한다 → `/authorize`가 허용 화면(`/connect`)으로 보낸다 → 로그인한 사람이 허용하면 인증 코드를 들고 AI 도구로 돌아간다 → `/token`에서 토큰으로 바꾼다. 이 경로들은 MCP 라이브러리가 만들고, 저장과 허용은 `domain/connect.py`가 한다.
- 도구 8종

  | 도구 | 답하는 질문 |
  |---|---|
  | `get_risk_grade` | 이 차주의 상태와 해당 지표, 지표에 든 근거 사고 |
  | `get_accident_detail` | 누구와 어떤 사고로 이어졌는지, 반복 관계, 단계별 인원과 합계. 조회 대상의 반복 관계망·같은 상대 반복 값과 단계 |
  | `get_linked_borrowers` | 주변(연결된) 차주의 상태, 위험·주의인 사람의 해당 지표 |
  | `get_factors` | 지표별 값과 전체에서의 위치 |
  | `get_payment_history` | 사고·청구 이력과 합계(최근 N년·N개월 또는 연·월 지정). 청구마다 증권·지급대상·지급사유별 심사결과와 지급액(지급내역). 조회 대상의 종합 상태와 지표별 값·단계, 용어 뜻 |
  | `make_risk_report` | PDF 리포트(달라고 할 때만, 한 번에 한 사람) |
  | `get_criteria` | 기준표, 상태별 전체 인원 |
  | `update_criteria` | 기준값 바꾸기(말한 지표·값만, 저장 전 미리보기) |

  이력·연결 관계 응답에도 지표 값과 단계를 붙인다. 지표 하나만 물어 이 도구들만 불러도 위험·주의·정상을 답하게 하려는 것이다.
- 토큰은 허용한 계정에 묶인다. AI 도구 연결 화면은 로그인한 계정으로 연결된 AI 도구와 최근 호출 내역을 보여 주고, 연결을 해제하면 그 토큰은 바로 막힌다.
- AI 도구가 만든 PDF 주소는 ICP에 로그인한 브라우저에서 열린다.

## 알아 둘 점

- 조회용 DB(`backend/data/app.db`)는 모의DB 가공본이다. 저장소에 올리지 않고 밖으로 보내지 않는다.
- 서비스 DB 파일(`backend/data/service.db`)과 PDF(`backend/reports/`)는 저장소에 올리지 않는다.
- 조회 API 목록: 서버 실행 후 http://127.0.0.1:8770/api/docs
