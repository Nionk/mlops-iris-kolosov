import json
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from app.api import router
from app.model_service import ModelService

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("iris_api")


@asynccontextmanager
async def lifespan(app):
    service = ModelService()
    service.load()
    app.state.model_service = service
    app.state.metrics = {"requests_total": 0, "total_latency_ms": 0.0}
    yield


app = FastAPI(title="Сервис классификации Iris", version="1.0.0", lifespan=lifespan)


@app.middleware("http")
async def log_and_measure(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    start = time.perf_counter()
    response = await call_next(request)
    latency_ms = round((time.perf_counter() - start) * 1000, 3)

    if hasattr(request.app.state, "metrics"):
        request.app.state.metrics["requests_total"] += 1
        request.app.state.metrics["total_latency_ms"] += latency_ms

    response.headers["X-Request-ID"] = request_id
    logger.info(
        json.dumps(
            {
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "latency_ms": latency_ms,
            }
        )
    )
    return response


app.include_router(router)
