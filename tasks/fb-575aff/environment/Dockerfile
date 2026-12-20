FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install -q uv==0.11.29
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN curl -fsSL https://codeload.github.com/tomerfiliba/plumbum/tar.gz/525bc9d7f621e284cdb43b03acffecb7a3b82641 | tar xz --strip-components=1 -C /app
RUN uv venv /opt/venv --python /usr/local/bin/python3.12
ENV PATH=/opt/venv/bin:$PATH SETUPTOOLS_SCM_PRETEND_VERSION=1.10.0
RUN uv pip install --python /opt/venv/bin/python typing_extensions==4.15.0 pytest==8.4.2 iniconfig==2.3.1 packaging==26.4 pluggy==1.7.0 pygments==2.21.0 hatchling==1.27.0 hatch-vcs==0.5.0 editables==0.5 pytest-timeout==2.4.0 pytest-mock==3.15.1
RUN uv pip install --python /opt/venv/bin/python --no-deps --no-build-isolation -e /app
COPY candidate.patch /tmp/candidate.patch
RUN git init -q \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=maintainer -c user.email=maintainer@example.com commit -qm "Base before the fix" \
 && git apply /tmp/candidate.patch \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=contributor -c user.email=contributor@example.com commit -qm "Fix BrokenPipeError when piping CLI help output to head" \
 && rm /tmp/candidate.patch \
 && mkdir -p /app/review
