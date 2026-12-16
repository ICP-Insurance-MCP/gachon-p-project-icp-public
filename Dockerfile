# 화면을 빌드한 뒤 서버 이미지에 넣는다. 컨테이너 하나가 화면·조회 API·MCP 를 모두 내보낸다.
# 조회용 DB(backend/data/app.db)는 저장소에 없다. scripts.build_db 로 먼저 만든 뒤 빌드한다.
# 만든 이미지에는 조회용 DB(모의DB 가공본)가 들어가므로 이미지를 공개 저장소에 올리지 않는다.

# 1) 화면 빌드
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2) 서버
FROM python:3.11-slim-bookworm

# PDF 리포트를 만드는 Chromium 과 한글 글꼴
RUN apt-get update \
 && apt-get install -y --no-install-recommends chromium fonts-noto-cjk \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.8.22 /uv /usr/local/bin/uv

WORKDIR /app/backend
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev

COPY backend/criteria.json ./
COPY backend/app ./app
COPY backend/scripts ./scripts
COPY backend/data/app.db ./data/app.db
COPY --from=web /web/dist /app/frontend/dist

# /data: 연결 키, 화면에서 바꾼 기준값, 만든 PDF. 재시작해도 남기려면 볼륨을 붙인다.
RUN mkdir /data
ENV PATH="/app/backend/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Seoul \
    HOST=0.0.0.0 \
    ICP_PORT=8770 \
    ICP_DATA_DIR=/data \
    ICP_CHROME_NO_SANDBOX=1

EXPOSE 8770
CMD ["python", "-m", "app.main"]
