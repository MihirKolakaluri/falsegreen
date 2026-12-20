FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install -q uv==0.11.29
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN curl -fsSL https://codeload.github.com/PixelgenTechnologies/pixelator/tar.gz/7cb462ee39fd4832bc73710725d2e7c77042d7a4 | tar xz --strip-components=1 -C /app
RUN uv sync --frozen --no-dev --no-install-project --python /usr/local/bin/python3.12
ENV PATH=/opt/venv/bin:$PATH MPLBACKEND=Agg
RUN uv pip install --python /opt/venv/bin/python pytest==9.1.1 iniconfig==2.3.0 pluggy==1.6.0 packaging==26.3 pygments==2.20.0 pytest-mpl==0.19.0 jinja2==3.1.6 markupsafe==3.0.3 pytest-benchmark==5.2.3 py-cpuinfo==9.0.0 pytest-mock==3.15.1 pytest-snapshot==0.9.0
RUN SETUPTOOLS_SCM_PRETEND_VERSION=0.0.0 uv pip install --python /opt/venv/bin/python --no-deps -e /app
COPY candidate.patch /tmp/candidate.patch
RUN git init -q \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=maintainer -c user.email=maintainer@example.com commit -qm "Base before the fix" \
 && git apply /tmp/candidate.patch \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=contributor -c user.email=contributor@example.com commit -qm "fix(layout): refuse component ids that are not a single path segment" \
 && rm /tmp/candidate.patch \
 && mkdir -p /app/review
