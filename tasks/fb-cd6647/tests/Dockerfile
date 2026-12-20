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
COPY . /tests/
RUN useradd -m -u 1500 runner \
 && mkdir -p /grade \
 && for p in /tests/*.patch; do t=$(basename $p .patch); cp -a /app /grade/$t \
      && (cd /grade/$t && git apply $p && git init -q && git add -A && GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00" GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00" git -c user.name=maintainer -c user.email=maintainer@example.com commit -qm tree) || exit 1; done \
 && find /app -mindepth 1 -delete \
 && chmod 700 /tests /grade \
 && (find / -xdev -type f -perm -0002 -exec chmod o-w {} + || true) \
 && (python -m compileall -q -j 0 /opt/venv > /dev/null 2>&1 || true)
