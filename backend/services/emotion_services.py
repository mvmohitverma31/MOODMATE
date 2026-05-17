from pathlib import Path

import joblib
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "model" / "emotion_model.pkl"
MODEL_BUNDLE_PATH = BASE_DIR / "model" / "emotion_model_bundle.joblib"
MODEL_METRICS_PATH = BASE_DIR / "model" / "emotion_model_metrics.json"
DEFAULT_QUESTION_COLUMNS = [f"q{i}" for i in range(1, 31)]
DEFAULT_EMOTION_NAMES = [
    "stress", "anxiety", "sadness", "anger", "loneliness", "overwhelm",
    "boredom", "calm", "confidence", "hope",
    "fear", "guilt", "shame", "frustration", "excitement", "gratitude"
]
EMPTY_CALIBRATION = {
    emotion: {
        "mean": 0.0,
        "p50": 0.0,
        "p75": 0.0,
        "p90": 0.0,
        "std": 0.0,
    }
    for emotion in DEFAULT_EMOTION_NAMES
}
EMPTY_METRICS = {
    "overall_r2": None,
    "overall_mae": None,
    "per_emotion_r2": {},
    "per_emotion_mae": {},
    "selected_model": "unknown",
}


def load_model_assets() -> tuple[object, list[str], list[str], dict[str, dict[str, float]], dict]:
    if MODEL_BUNDLE_PATH.exists():
        bundle = joblib.load(MODEL_BUNDLE_PATH)
        return (
            bundle["model"],
            list(bundle.get("feature_columns", DEFAULT_QUESTION_COLUMNS)),
            list(bundle.get("emotion_names", DEFAULT_EMOTION_NAMES)),
            dict(bundle.get("calibration", EMPTY_CALIBRATION)),
            {
                "bundle_path": str(MODEL_BUNDLE_PATH),
                "model_path": str(MODEL_PATH),
                "formula_version": bundle.get("formula_version", "unknown"),
                "created_at_utc": bundle.get("created_at_utc"),
                "selected_model": bundle.get("metrics", {}).get("selected_model", "unknown"),
                "metrics": bundle.get("metrics", EMPTY_METRICS),
            },
        )

    metrics = EMPTY_METRICS
    if MODEL_METRICS_PATH.exists():
        import json
        metrics = json.loads(MODEL_METRICS_PATH.read_text(encoding="utf-8"))

    return (
        joblib.load(MODEL_PATH),
        DEFAULT_QUESTION_COLUMNS,
        DEFAULT_EMOTION_NAMES,
        EMPTY_CALIBRATION,
        {
            "bundle_path": None,
            "model_path": str(MODEL_PATH),
            "formula_version": "legacy",
            "created_at_utc": None,
            "selected_model": metrics.get("selected_model", "unknown"),
            "metrics": metrics,
        },
    )


model, QUESTION_COLUMNS, EMOTION_NAMES, EMOTION_CALIBRATION, MODEL_METADATA = load_model_assets()


def predict_emotions(q_values):
    numeric_values = np.array(q_values, dtype=float)
    if numeric_values.size != len(QUESTION_COLUMNS):
        raise ValueError(f"Expected {len(QUESTION_COLUMNS)} question values, received {numeric_values.size}")

    q_frame = pd.DataFrame([numeric_values], columns=QUESTION_COLUMNS)
    prediction = model.predict(q_frame)[0]

    return {
        emotion: max(0.0, min(1.0, float(score)))
        for emotion, score in zip(EMOTION_NAMES, prediction)
    }
