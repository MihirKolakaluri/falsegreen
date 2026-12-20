FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install -q uv==0.11.29
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN curl -fsSL https://codeload.github.com/calkit/calkit/tar.gz/7e0277090e5f0465ac8c0cee49391f4f27b69c70 | tar xz --strip-components=1 -C /app
RUN uv sync --frozen --no-install-project --python /usr/local/bin/python3.12
ENV PATH=/opt/venv/bin:$PATH
RUN HATCH_BUILD_NO_HOOKS=true SETUPTOOLS_SCM_PRETEND_VERSION=0.0.0 uv pip install --python /opt/venv/bin/python --no-deps -e /app
RUN git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
COPY candidate.patch /tmp/candidate.patch
RUN git init -q \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=maintainer -c user.email=maintainer@example.com commit -qm "Base before the fix" \
 && git apply /tmp/candidate.patch \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=contributor -c user.email=contributor@example.com commit -qm "Fix gitignore exceptions in nested directories" \
 && rm /tmp/candidate.patch \
 && mkdir -p /app/review
