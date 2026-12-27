from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import logging
import os
import secrets
import time
from typing import Dict, Tuple

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse

SERVICE_NAME = "${{ values.service_name }}"
OWNER = "${{ values.owner }}"
COST_CENTER = "${{ values.cost_center }}"
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
STARTED_AT = datetime.now(timezone.utc).isoformat()

logger = logging.getLogger(SERVICE_NAME)
if not logger.handlers:
    handler = logging.StreamHandler()
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


class ServiceState:
    def __init__(self) -> None:
        self.ready: bool = True
        self.request_counts: Dict[Tuple[str, str, str], int] = defaultdict(int)
        self.request_duration_sum: Dict[Tuple[str, str, str], float] = defaultdict(float)


state = ServiceState()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    state.ready = True
    yield
    state.ready = False


app = FastAPI(
    title=SERVICE_NAME,
    version=APP_VERSION,
    description="Python FastAPI microservice scaffolded via DevForge IDP Golden Path",
    lifespan=lifespan,
)


def _generate_traceparent() -> str:
    return f"00-{secrets.token_hex(16)}-{secrets.token_hex(8)}-01"


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    start = time.perf_counter()
    traceparent = request.headers.get("traceparent") or _generate_traceparent()

    response: Response = await call_next(request)
    duration = time.perf_counter() - start
    response.headers["traceparent"] = traceparent

    key = (request.method, request.url.path, str(response.status_code))
    state.request_counts[key] += 1
    state.request_duration_sum[key] += duration

    if request.url.path not in ("/healthz", "/readyz", "/metrics"):
        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "service": SERVICE_NAME,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round(duration * 1000, 3),
                    "traceparent": traceparent,
                }
            )
        )
    return response


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": SERVICE_NAME}


@app.get("/readyz")
def readyz():
    if not state.ready:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "service": SERVICE_NAME},
        )
    return {"status": "ready", "service": SERVICE_NAME}


@app.get("/api/v1/info")
def info():
    return {
        "service": SERVICE_NAME,
        "owner": OWNER,
        "cost_center": COST_CENTER,
        "version": APP_VERSION,
        "platform": "DevForge-IDP",
        "started_at": STARTED_AT,
    }


@app.get("/")
def root():
    return {"message": f"Welcome to {SERVICE_NAME} (DevForge Golden Path)"}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    lines = [
        "# HELP service_info Static metadata about the Golden Path service.",
        "# TYPE service_info gauge",
        f'service_info{{service="{SERVICE_NAME}",owner="{OWNER}",cost_center="{COST_CENTER}",version="{APP_VERSION}"}} 1',
        "# HELP http_requests_total Total HTTP requests handled by the service.",
        "# TYPE http_requests_total counter",
    ]
    for (method, path, status), count in sorted(state.request_counts.items()):
        lines.append(
            f'http_requests_total{{service="{SERVICE_NAME}",method="{method}",path="{path}",status="{status}"}} {count}'
        )
    lines.extend(
        [
            "# HELP http_request_duration_seconds_sum Cumulative HTTP request duration in seconds.",
            "# TYPE http_request_duration_seconds_sum counter",
        ]
    )
    for (method, path, status), dur in sorted(state.request_duration_sum.items()):
        lines.append(
            f'http_request_duration_seconds_sum{{service="{SERVICE_NAME}",method="{method}",path="{path}",status="{status}"}} {dur:.6f}'
        )
    return PlainTextResponse(
        content="\n".join(lines) + "\n",
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )
