# Tool: GitHub Copilot
# AI Contribution: 100%
# Verification: tests/test_security.py

FROM python:3.12-alpine@sha256:f78d4aeebc7903c6a445e7480e2d765dc0f67e6d235564e66f1f556172e60612 AS dependencies
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements-dev.txt ./
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt

FROM dependencies AS test
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements-dev.txt \
 && chown 10001:10001 /app \
 && python -m pip uninstall --yes pip setuptools
COPY --chown=10001:10001 app/ ./app/
COPY --chown=10001:10001 tests/ ./tests/
COPY --chown=10001:10001 pytest.ini ./
USER 10001:10001
CMD ["python", "-m", "pytest"]

FROM dependencies AS runtime
RUN python -m pip uninstall --yes pip setuptools
COPY app/ ./app/
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
