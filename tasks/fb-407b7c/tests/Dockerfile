FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install -q uv==0.11.29
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN curl -fsSL https://codeload.github.com/microsoft/spec-to-agents/tar.gz/1126bb2b68611dace511623592c668f5ea5d523f | tar xz --strip-components=1 -C /app
RUN uv venv /opt/venv --python /usr/local/bin/python3.12
ENV PATH=/opt/venv/bin:$PATH
RUN uv pip install --python /opt/venv/bin/python --no-deps agent-framework-core==1.0.0b251028 aiofiles==25.1.0 annotated-types==0.7.0 anyio==4.11.0 asgiref==3.10.0 attrs==25.4.0 azure-core==1.36.0 azure-core-tracing-opentelemetry==1.0.0b12 azure-identity==1.25.1 azure-monitor-opentelemetry==1.8.1 azure-monitor-opentelemetry-exporter==1.0.0b44 certifi==2025.10.5 cffi==2.0.0 charset-normalizer==3.4.4 click==8.3.0 cryptography==46.0.3 distro==1.9.0 fixedint==0.1.6 googleapis-common-protos==1.71.0 grpcio==1.76.0 h11==0.16.0 httpcore==1.0.9 httpx==0.28.1 httpx-sse==0.4.3 idna==3.11 importlib-metadata==8.7.0 iniconfig==2.3.0 isodate==0.7.2 jiter==0.11.1 jsonschema==4.25.1 jsonschema-specifications==2025.9.1 markdown-it-py==4.0.0 mcp==1.20.0 mdurl==0.1.2 msal==1.34.0 msal-extensions==1.3.1 msrest==0.7.1 oauthlib==3.3.1 openai==1.109.1 opentelemetry-api==1.38.0 opentelemetry-exporter-otlp-proto-common==1.38.0 opentelemetry-exporter-otlp-proto-grpc==1.38.0 opentelemetry-instrumentation==0.59b0 opentelemetry-instrumentation-asgi==0.59b0 opentelemetry-instrumentation-dbapi==0.59b0 opentelemetry-instrumentation-django==0.59b0 opentelemetry-instrumentation-fastapi==0.59b0 opentelemetry-instrumentation-flask==0.59b0 opentelemetry-instrumentation-psycopg2==0.59b0 opentelemetry-instrumentation-requests==0.59b0 opentelemetry-instrumentation-urllib==0.59b0 opentelemetry-instrumentation-urllib3==0.59b0 opentelemetry-instrumentation-wsgi==0.59b0 opentelemetry-proto==1.38.0 opentelemetry-resource-detector-azure==0.1.5 opentelemetry-sdk==1.38.0 opentelemetry-semantic-conventions==0.59b0 opentelemetry-semantic-conventions-ai==0.4.13 opentelemetry-util-http==0.59b0 packaging==25.0 pluggy==1.6.0 protobuf==6.33.0 psutil==7.1.2 pycparser==2.23 pydantic==2.12.3 pydantic-core==2.41.4 pydantic-settings==2.11.0 pygments==2.19.2 pyjwt==2.10.1 pytest==8.4.2 pytest-asyncio==1.2.0 python-dotenv==1.2.1 python-multipart==0.0.20 referencing==0.37.0 requests==2.32.5 requests-oauthlib==2.0.0 rich==14.2.0 rpds-py==0.28.0 sniffio==1.3.1 sse-starlette==3.0.3 starlette==0.50.0 tqdm==4.67.1 typing-extensions==4.15.0 typing-inspection==0.4.2 urllib3==2.5.0 uvicorn==0.38.0 websockets==15.0.1 wrapt==1.17.3 zipp==3.23.0
RUN uv pip install --python /opt/venv/bin/python --no-deps -e /app
COPY . /tests/
RUN useradd -m -u 1500 runner \
 && mkdir -p /grade \
 && for p in /tests/*.patch; do t=$(basename $p .patch); cp -a /app /grade/$t \
      && (cd /grade/$t && git apply $p && git init -q && git add -A && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=maintainer -c user.email=maintainer@example.com commit -qm tree) || exit 1; done \
 && find /app -mindepth 1 -delete \
 && chmod 700 /tests /grade \
 && (find / -xdev -type f -perm -0002 -exec chmod o-w {} + || true) \
 && (python -m compileall -q -j 0 /opt/venv > /dev/null 2>&1 || true)
