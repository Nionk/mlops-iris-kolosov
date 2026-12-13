import logging
import sys

from fastapi import APIRouter, HTTPException, Request

from app.schemas import (
    BatchPredictRequest,
    BatchPredictResponse,
    HealthResponse,
    IrisFeatures,
    MetricsResponse,
    PredictResponse,
)

router = APIRouter()
logger = logging.getLogger("iris_api")


@router.get(
    "/health",
    summary="Проверка работы сервиса и модели",
    response_model=HealthResponse,
    responses={503: {"description": "Модель не загружена"}},
)
def health(request: Request):
    service = getattr(request.app.state, "model_service", None)
    if service is None or service.model is None:
        raise HTTPException(status_code=503, detail="Model is not loaded")
    return {"status": "ok", "model_version": service.model_version}


@router.get(
    "/metrics",
    summary="Количество запросов и средняя задержка",
    response_model=MetricsResponse,
)
def get_metrics(request: Request):
    stats = request.app.state.metrics
    total = stats["requests_total"]
    avg = round(stats["total_latency_ms"] / total, 3) if total > 0 else 0.0
    return {"requests_total": total, "avg_latency_ms": avg}


@router.post(
    "/api/v1/predict",
    summary="Предсказание класса для одного объекта",
    response_model=PredictResponse,
    responses={
        422: {"description": "Ошибка валидации входных данных"},
        500: {"description": "Ошибка инференса"},
    },
)
def predict(payload: IrisFeatures, request: Request):
    try:
        return request.app.state.model_service.predict_one(payload)
    except Exception:
        logger.exception("Inference failed")
        raise HTTPException(status_code=500, detail="Inference failed")


@router.post(
    "/api/v1/predict-batch",
    summary="Предсказание классов для батча объектов",
    response_model=BatchPredictResponse,
    responses={
        422: {"description": "Ошибка валидации входных данных"},
        500: {"description": "Ошибка инференса"},
    },
)
def predict_batch(payload: BatchPredictRequest, request: Request):
    try:
        return request.app.state.model_service.predict_batch(payload.items)
    except Exception:
        logger.exception("Inference failed")
        raise HTTPException(status_code=500, detail="Inference failed")
