FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install -q uv==0.11.29
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN curl -fsSL https://codeload.github.com/onnx/sklearn-onnx/tar.gz/8877b736192e9ada0b9e4392056966c762f173e9 | tar xz --strip-components=1 -C /app
RUN uv venv /opt/venv --python /usr/local/bin/python3.12
ENV PATH=/opt/venv/bin:$PATH
RUN uv pip install --python /opt/venv/bin/python numpy==2.5.5 scipy==1.18.1 scikit-learn==1.7.2 joblib==1.6.0 threadpoolctl==3.8.0 onnx==1.24.0 ml_dtypes==0.7.0 protobuf==7.37.1 onnxruntime==1.32.0 flatbuffers==26.12.11 packaging==26.4 pytest==8.4.2 iniconfig==2.3.1 pluggy==1.7.0 pygments==2.21.0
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
