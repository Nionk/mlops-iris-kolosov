import joblib
import pytest
from fastapi.testclient import TestClient

from app.main import app
from train_model import train

SAMPLE_1 = {
    "sepal_length": 5.1,
    "sepal_width": 3.5,
    "petal_length": 1.4,
    "petal_width": 0.2,
}

SAMPLE_2 = {
    "sepal_length": 6.3,
    "sepal_width": 3.3,
    "petal_length": 6.0,
    "petal_width": 2.5,
}


@pytest.fixture(scope="module")
def trained_dir(tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("models")
    train(
        {
            "model_dir": str(out_dir),
            "model_version": "1.0.0",
            "n_estimators": 20,
            "test_size": 0.3,
            "random_state": 42,
        }
    )
    return out_dir


@pytest.fixture()
def client(trained_dir, monkeypatch):
    monkeypatch.setenv("MODEL_DIR", str(trained_dir))
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "broken", "model_version": "1.0.0"}
    assert "X-Request-ID" in r.headers


def test_predict_matches_model(client, trained_dir):
    r = client.post("/api/v1/predict", json=SAMPLE_1)
    assert r.status_code == 200
    body = r.json()

    model = joblib.load(trained_dir / "iris_random_forest.joblib")
    row = [[5.1, 3.5, 1.4, 0.2]]
    expected_class = int(model.predict(row)[0])
    expected_probs = model.predict_proba(row)[0]

    assert body["predicted_class"] == expected_class
    assert body["model_version"] == "1.0.0"
    assert len(body["probabilities"]) == 3
    assert abs(sum(body["probabilities"]) - 1.0) <= 1e-6
    for got, exp in zip(body["probabilities"], expected_probs):
        assert abs(got - float(exp)) <= 1e-6


def test_predict_batch_order(client):
    r1 = client.post("/api/v1/predict", json=SAMPLE_1).json()
    r2 = client.post("/api/v1/predict", json=SAMPLE_2).json()

    rb = client.post("/api/v1/predict-batch", json={"items": [SAMPLE_1, SAMPLE_2]})
    assert rb.status_code == 200
    body = rb.json()

    assert body["model_version"] == "1.0.0"
    assert len(body["predictions"]) == 2
    assert body["predictions"][0]["predicted_class"] == r1["predicted_class"]
    assert body["predictions"][1]["predicted_class"] == r2["predicted_class"]


def test_empty_batch_422(client):
    r = client.post("/api/v1/predict-batch", json={"items": []})
    assert r.status_code == 422


def test_oversized_batch_422(client):
    r = client.post("/api/v1/predict-batch", json={"items": [SAMPLE_1] * 65})
    assert r.status_code == 422


def test_missing_feature_422(client):
    bad = {"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4}
    r = client.post("/api/v1/predict", json=bad)
    assert r.status_code == 422


def test_negative_value_422(client):
    bad = dict(SAMPLE_1)
    bad["petal_width"] = -0.2
    r = client.post("/api/v1/predict", json=bad)
    assert r.status_code == 422


def test_extra_field_422(client):
    bad = dict(SAMPLE_1)
    bad["color"] = "blue"
    r = client.post("/api/v1/predict", json=bad)
    assert r.status_code == 422


def test_docs_and_openapi(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_metrics_endpoint(client):
    client.get("/health")
    r = client.get("/metrics")
    assert r.status_code == 200
    body = r.json()
    assert body["requests_total"] >= 1
    assert body["avg_latency_ms"] >= 0
