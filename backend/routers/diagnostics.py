from fastapi import APIRouter
from prompts import Q_KEYS
from services.emotion_services import EMOTION_NAMES, MODEL_METADATA

router = APIRouter(prefix="", tags=["diagnostics"])


@router.get("/diagnostics/model")
def model_diagnostics():
    metrics = MODEL_METADATA.get("metrics", {})
    weakest_emotions = sorted(
        (
            {"emotion": emotion, "r2": round(float(score), 4)}
            for emotion, score in metrics.get("per_emotion_r2", {}).items()
        ),
        key=lambda item: item["r2"],
    )[:5]
    strongest_emotions = sorted(
        (
            {"emotion": emotion, "r2": round(float(score), 4)}
            for emotion, score in metrics.get("per_emotion_r2", {}).items()
        ),
        key=lambda item: item["r2"],
        reverse=True,
    )[:5]

    return {
        "status": "ok",
        "model": {
            "selected_model": MODEL_METADATA.get("selected_model"),
            "formula_version": MODEL_METADATA.get("formula_version"),
            "created_at_utc": MODEL_METADATA.get("created_at_utc"),
            "feature_count": len(Q_KEYS),
            "emotion_count": len(EMOTION_NAMES),
            "bundle_path": MODEL_METADATA.get("bundle_path"),
            "model_path": MODEL_METADATA.get("model_path"),
        },
        "metrics": {
            "overall_r2": metrics.get("overall_r2"),
            "overall_mae": metrics.get("overall_mae"),
            "strongest_emotions": strongest_emotions,
            "weakest_emotions": weakest_emotions,
        },
    }
