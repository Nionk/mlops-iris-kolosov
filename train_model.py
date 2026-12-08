import json
import os
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split


def get_config():
    model_dir = os.getenv("MODEL_DIR", "/app/models")
    model_version = os.getenv("MODEL_VERSION", "1.0.0")

    try:
        n_estimators = int(os.getenv("N_ESTIMATORS", "100"))
    except ValueError:
        raise ValueError("N_ESTIMATORS must be an integer")

    try:
        test_size = float(os.getenv("TEST_SIZE", "0.3"))
    except ValueError:
        raise ValueError("TEST_SIZE must be a number")

    try:
        random_state = int(os.getenv("RANDOM_STATE", "42"))
    except ValueError:
        raise ValueError("RANDOM_STATE must be an integer")

    if n_estimators < 1:
        raise ValueError("N_ESTIMATORS must be >= 1")
    if not (0 < test_size < 1):
        raise ValueError("TEST_SIZE must be between 0 and 1")
    if not model_version.strip():
        raise ValueError("MODEL_VERSION must not be empty")

    return {
        "model_dir": model_dir,
        "model_version": model_version,
        "n_estimators": n_estimators,
        "test_size": test_size,
        "random_state": random_state,
    }


def train(config=None):
    if config is None:
        config = get_config()

    model_dir = Path(config["model_dir"])
    model_dir.mkdir(parents=True, exist_ok=True)

    iris = load_iris()
    x_train, x_test, y_train, y_test = train_test_split(
        iris.data,
        iris.target,
        test_size=config["test_size"],
        random_state=config["random_state"],
        stratify=iris.target,
    )

    model = RandomForestClassifier(
        n_estimators=config["n_estimators"],
        random_state=config["random_state"],
    )
    model.fit(x_train, y_train)

    preds = model.predict(x_test)
    accuracy = round(float(accuracy_score(y_test, preds)), 4)

    model_path = model_dir / "iris_random_forest.joblib"
    metrics_path = model_dir / "metrics.json"

    joblib.dump(model, model_path)

    metrics = {
        "model_version": config["model_version"],
        "dataset": "iris",
        "accuracy": accuracy,
        "n_samples_train": len(x_train),
        "n_samples_test": len(x_test),
        "n_estimators": config["n_estimators"],
        "test_size": config["test_size"],
        "random_state": config["random_state"],
        "classes": iris.target_names.tolist(),
        "feature_names": list(iris.feature_names),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"Model saved to {model_path}")
    print(f"Metrics saved to {metrics_path}")
    print(f"Accuracy: {accuracy}")
    return metrics


if __name__ == "__main__":
    try:
        train()
    except ValueError as err:
        raise SystemExit(f"Configuration error: {err}")
