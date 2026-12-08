from pydantic import BaseModel, ConfigDict, Field


class IrisFeatures(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "sepal_length": 5.1,
                "sepal_width": 3.5,
                "petal_length": 1.4,
                "petal_width": 0.2,
            }
        },
    )

    sepal_length: float = Field(gt=0)
    sepal_width: float = Field(gt=0)
    petal_length: float = Field(gt=0)
    petal_width: float = Field(gt=0)


class BatchPredictRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "sepal_length": 5.1,
                        "sepal_width": 3.5,
                        "petal_length": 1.4,
                        "petal_width": 0.2,
                    },
                    {
                        "sepal_length": 6.3,
                        "sepal_width": 3.3,
                        "petal_length": 6.0,
                        "petal_width": 2.5,
                    },
                ]
            }
        },
    )

    items: list[IrisFeatures] = Field(min_length=1, max_length=64)


class HealthResponse(BaseModel):
    status: str
    model_version: str


class PredictionItem(BaseModel):
    predicted_class: int
    class_name: str
    probabilities: list[float]


class PredictResponse(BaseModel):
    predicted_class: int
    class_name: str
    probabilities: list[float]
    model_version: str
    latency_ms: float


class BatchPredictResponse(BaseModel):
    predictions: list[PredictionItem]
    model_version: str
    latency_ms: float


class MetricsResponse(BaseModel):
    requests_total: int
    avg_latency_ms: float
