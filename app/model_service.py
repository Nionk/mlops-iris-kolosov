import json
import os
import time
from pathlib import Path

import joblib


FEATURE_MAP = {
    "sepal length (cm)": "sepal_length",
    "sepal width (cm)": "sepal_width",
    "petal length (cm)": "petal_length",
    "petal width (cm)": "petal_width",
}


class ModelService:
    def __init__(self):
        self.model = None
        self.model_version = None
        self.classes = []
        self.feature_names = []

    def load(self, model_dir=None):
        base = Path(model_dir or os.getenv("MODEL_DIR", "models"))
        model_path = base / "iris_random_forest.joblib"
        metrics_path = base / "metrics.json"

        if not model_path.exists():
            raise FileNotFoundError("Model file not found")
        if not metrics_path.exists():
            raise FileNotFoundError("Metrics file not found")

        self.model = joblib.load(model_path)
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        self.model_version = metrics["model_version"]
        self.classes = metrics["classes"]
        self.feature_names = metrics["feature_names"]

    def to_row(self, item):
        return [getattr(item, FEATURE_MAP[name]) for name in self.feature_names]

    def predict_one(self, item):
        start = time.perf_counter()
        probs = self.model.predict_proba([self.to_row(item)])[0]
        pred_class = int(self.model.classes_[int(probs.argmax())])
        latency_ms = round((time.perf_counter() - start) * 1000, 3)

        return {
            "predicted_class": pred_class,
            "class_name": self.classes[pred_class],
            "probabilities": [float(p) for p in probs],
            "model_version": self.model_version,
            "latency_ms": latency_ms,
        }

    def predict_batch(self, items):
        start = time.perf_counter()
        rows = [self.to_row(item) for item in items]
        probs_batch = self.model.predict_proba(rows)
        latency_ms = round((time.perf_counter() - start) * 1000, 3)

        predictions = []
        for probs in probs_batch:
            pred_class = int(self.model.classes_[int(probs.argmax())])
            predictions.append(
                {
                    "predicted_class": pred_class,
                    "class_name": self.classes[pred_class],
                    "probabilities": [float(p) for p in probs],
                }
            )

        return {
            "predictions": predictions,
            "model_version": self.model_version,
            "latency_ms": latency_ms,
        }
