# syntax=docker/dockerfile:1.7

FROM python:3.12-slim AS builder
WORKDIR /build

COPY portal/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEVFORGE_ROOT=/workspace \
    DEVFORGE_OUTPUT_DIR=/tmp/generated-services

RUN addgroup --system --gid 10001 appgroup \
    && adduser --system --uid 10001 --ingroup appgroup --no-create-home appuser

WORKDIR /workspace
COPY --from=builder /install /usr/local
COPY portal ./portal
COPY templates ./templates
COPY charts ./charts
COPY gitops ./gitops

ENV PYTHONPATH=/workspace/portal
EXPOSE 8000
USER 10001:10001

CMD ["uvicorn", "devforge.web:app", "--host", "0.0.0.0", "--port", "8000"]
