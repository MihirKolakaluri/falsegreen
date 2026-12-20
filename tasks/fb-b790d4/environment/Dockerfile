FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install -q uv==0.11.29
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN curl -fsSL https://codeload.github.com/sqlfluff/sqlfluff/tar.gz/ac00c36673d4d0145073b6a4d5641c54265ab76d | tar xz --strip-components=1 -C /app
RUN uv venv /opt/venv --python /usr/local/bin/python3.12
ENV PATH=/opt/venv/bin:$PATH
RUN uv pip install --python /opt/venv/bin/python chardet==7.7.0 click==8.3.3 colorama==0.4.6 diff-cover==12.0.0 jinja2==3.1.6 markupsafe==3.0.4 pathspec==1.1.1 platformdirs==4.16.0 pluggy==1.7.0 pygments==2.21.0 pyyaml==6.0.5 regex==2026.12.19 tblib==3.2.2 tqdm==4.70.2 pytest==8.4.2 hypothesis==6.140.2 attrs==26.1.0 iniconfig==2.3.1 packaging==26.4 sortedcontainers==2.4.0
RUN uv pip install --python /opt/venv/bin/python --no-deps -e /app
COPY candidate.patch /tmp/candidate.patch
RUN git init -q \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=maintainer -c user.email=maintainer@example.com commit -qm "Base before the fix" \
 && git apply /tmp/candidate.patch \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=contributor -c user.email=contributor@example.com commit -qm "Fix placeholder colon param incorrectly prefixed with table alias when followed by `::` cast" \
 && rm /tmp/candidate.patch \
 && mkdir -p /app/review
