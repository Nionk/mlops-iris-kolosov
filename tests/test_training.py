import json

import joblib
import pytest

from train_model import get_config, train


def test_creates_model_and_metrics(tmp_path):
    config = {
        "model_dir": str(tmp_path),
        "model_version": "1.0.0",
        "n_estimators": 20,
        "test_size": 0.3,
        "random_state": 42,
    }

    metrics = train(config)

    model_path = tmp_path / "iris_random_forest.joblib"
    metrics_path = tmp_path / "metrics.json"

    assert model_path.exists()
    assert metrics_path.exists()

    with open(metrics_path, encoding="utf-8") as f:
        saved = json.load(f)

    expected_keys = {
        "model_version",
        "dataset",
        "accuracy",
        "n_samples_train",
        "n_samples_test",
        "n_estimators",
        "test_size",
        "random_state",
        "classes",
        "feature_names",
        "created_at_utc",
    }
    assert set(saved.keys()) == expected_keys
    assert saved == metrics
    assert saved["dataset"] == "iris"
    assert 0 <= saved["accuracy"] <= 1


def test_load_model_and_predict(tmp_path):
    config = {
        "model_dir": str(tmp_path),
        "model_version": "1.0.0",
        "n_estimators": 10,
        "test_size": 0.2,
        "random_state": 42,
    }
    train(config)

    model = joblib.load(tmp_path / "iris_random_forest.joblib")
    pred = model.predict([[5.1, 3.5, 1.4, 0.2]])
    assert len(pred) == 1
    assert pred[0] in (0, 1, 2)


def test_rejects_zero_estimators(monkeypatch):
    monkeypatch.setenv("N_ESTIMATORS", "0")
    with pytest.raises(ValueError, match="N_ESTIMATORS"):
        get_config()


@pytest.mark.parametrize("bad_size", ["0", "1"])
def test_rejects_invalid_test_size(monkeypatch, bad_size):
    monkeypatch.setenv("TEST_SIZE", bad_size)
    with pytest.raises(ValueError, match="TEST_SIZE"):
        get_config()


def test_reads_env_params(monkeypatch, tmp_path):
    monkeypatch.setenv("MODEL_DIR", str(tmp_path))
    monkeypatch.setenv("MODEL_VERSION", "2.0.0")
    monkeypatch.setenv("N_ESTIMATORS", "50")
    monkeypatch.setenv("TEST_SIZE", "0.25")
    monkeypatch.setenv("RANDOM_STATE", "7")

    config = get_config()

    assert config["model_dir"] == str(tmp_path)
    assert config["model_version"] == "2.0.0"
    assert config["n_estimators"] == 50
    assert config["test_size"] == 0.25
    assert config["random_state"] == 7
