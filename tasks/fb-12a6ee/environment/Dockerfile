FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install -q uv==0.11.29
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN curl -fsSL https://codeload.github.com/braintrustdata/braintrust-sdk-python/tar.gz/efade209148ee38f470a7ecfbc8bb76ecddfa084 | tar xz --strip-components=1 -C /app
WORKDIR /app/py
RUN uv sync --frozen --no-install-project --no-default-groups --group test --python /usr/local/bin/python3.12
ENV PATH=/opt/venv/bin:$PATH
RUN uv pip install --python /opt/venv/bin/python --no-deps -e /app/py
WORKDIR /app
COPY candidate.patch /tmp/candidate.patch
RUN git init -q \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=maintainer -c user.email=maintainer@example.com commit -qm "Base before the fix" \
 && git apply /tmp/candidate.patch \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=contributor -c user.email=contributor@example.com commit -qm "fix(logger): omit API keys from login mismatch errors" \
 && rm /tmp/candidate.patch \
 && mkdir -p /app/review
