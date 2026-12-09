# Tool: GitHub Copilot
# AI Contribution: 100%
# Verification: tests/test_security.py

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS dependencies
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements-dev.txt ./
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt

FROM dependencies AS test
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements-dev.txt
RUN addgroup --system --gid 10001 service \
 && adduser --system --uid 10001 --ingroup service --no-create-home service \
 && chown service:service /app
COPY --chown=10001:10001 app/ ./app/
COPY --chown=10001:10001 tests/ ./tests/
COPY --chown=10001:10001 pytest.ini ./
USER 10001:10001
CMD ["python", "-m", "pytest"]

FROM dependencies AS runtime
RUN addgroup --system --gid 10001 service \
 && adduser --system --uid 10001 --ingroup service --no-create-home service
COPY app/ ./app/
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
