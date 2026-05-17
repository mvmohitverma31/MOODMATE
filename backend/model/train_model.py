import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR.parent / "data" / "Responses.csv"
OUTPUT_DATA_PATH = BASE_DIR / "clean_emotion_data.csv"
MODEL_PATH = BASE_DIR / "emotion_model.pkl"
MODEL_BUNDLE_PATH = BASE_DIR / "emotion_model_bundle.joblib"
METRICS_PATH = BASE_DIR / "emotion_model_metrics.json"
FEATURE_COLUMNS = [f"q{i}" for i in range(1, 31)]
EMOTION_COLUMNS = [
    "stress", "anxiety", "sadness", "anger", "loneliness", "overwhelm",
    "boredom", "calm", "confidence", "hope",
    "fear", "guilt", "shame", "frustration", "excitement", "gratitude",
]
NON_QUESTION_COLUMNS = {
    "Timestamp",
    "Your NAME",
    "Age group",
    "Occupation",
    "When I feel stressed, I prefer to:",
}


def reverse_score(series: pd.Series) -> pd.Series:
    return 6 - series


def mean_of(*series: pd.Series) -> pd.Series:
    return pd.concat(series, axis=1).mean(axis=1)


def load_and_clean_responses() -> tuple[pd.DataFrame, list[str], list[str]]:
    df = pd.read_csv(DATA_PATH)
    df.columns = df.columns.str.strip()
    print("Initial shape:", df.shape)

    df = df.drop(columns=[col for col in ["Timestamp", "Your NAME"] if col in df.columns])

    rename_map = {}
    q_number = 1
    for col in df.columns:
        if col not in NON_QUESTION_COLUMNS:
            rename_map[col] = f"q{q_number}"
            q_number += 1

    df = df.rename(columns=rename_map)
    df = df.rename(columns={"Age group": "age_group", "Occupation": "occupation"})
    df = df.loc[:, ~df.columns.duplicated()]

    discovered_q_cols = sorted(
        [col for col in df.columns if col.startswith("q")],
        key=lambda value: int(value[1:]),
    )
    if len(discovered_q_cols) < len(FEATURE_COLUMNS):
        raise ValueError(f"Expected at least {len(FEATURE_COLUMNS)} survey questions, found {len(discovered_q_cols)}")

    extra_q_cols = discovered_q_cols[len(FEATURE_COLUMNS):]
    if extra_q_cols:
        print(f"Using {len(FEATURE_COLUMNS)} question features for live inference compatibility; extra questions ignored: {extra_q_cols}")

    df[FEATURE_COLUMNS] = df[FEATURE_COLUMNS].apply(pd.to_numeric, errors="coerce")
    df = df.dropna(subset=FEATURE_COLUMNS)

    for col in FEATURE_COLUMNS:
        df = df[(df[col] >= 1) & (df[col] <= 5)]

    df = df.reset_index(drop=True)
    print("Cleaned shape:", df.shape)
    return df, FEATURE_COLUMNS, extra_q_cols


def engineer_emotion_targets(df: pd.DataFrame) -> pd.DataFrame:
    targets = pd.DataFrame(index=df.index)

    targets["stress"] = mean_of(df["q5"], df["q10"], df["q11"], reverse_score(df["q12"]), reverse_score(df["q19"]))
    targets["anxiety"] = mean_of(df["q4"], df["q9"], reverse_score(df["q17"]), reverse_score(df["q30"]))
    targets["sadness"] = mean_of(df["q1"], df["q8"], reverse_score(df["q22"]), reverse_score(df["q30"]))
    targets["anger"] = mean_of(df["q2"], df["q3"], df["q6"], reverse_score(df["q12"]))
    targets["loneliness"] = mean_of(df["q7"], reverse_score(df["q25"]), reverse_score(df["q30"]))
    targets["overwhelm"] = mean_of(df["q5"], df["q10"], df["q11"], reverse_score(df["q24"]))
    targets["boredom"] = mean_of(df["q15"], df["q16"], df["q18"], reverse_score(df["q23"]))
    targets["calm"] = mean_of(df["q12"], df["q24"], df["q29"], df["q30"], reverse_score(df["q11"]))
    targets["confidence"] = mean_of(df["q13"], df["q17"], df["q19"], df["q26"])
    targets["hope"] = mean_of(df["q22"], df["q23"], df["q27"], df["q28"], df["q30"])
    targets["fear"] = mean_of(df["q4"], df["q9"], reverse_score(df["q17"]), reverse_score(df["q24"]))
    targets["guilt"] = mean_of(df["q9"], df["q10"], reverse_score(df["q30"]))
    targets["shame"] = mean_of(df["q7"], df["q8"], reverse_score(df["q25"]), reverse_score(df["q26"]))
    targets["frustration"] = mean_of(df["q2"], df["q3"], df["q8"], reverse_score(df["q14"]))
    targets["excitement"] = mean_of(df["q23"], df["q24"], df["q25"], df["q28"])
    targets["gratitude"] = mean_of(df["q22"], df["q25"], df["q26"], df["q27"])

    return targets / 5.0


def build_calibration(targets: pd.DataFrame) -> dict[str, dict[str, float]]:
    calibration = {}
    for emotion in EMOTION_COLUMNS:
        series = targets[emotion].astype(float)
        calibration[emotion] = {
            "mean": float(series.mean()),
            "p50": float(series.quantile(0.50)),
            "p75": float(series.quantile(0.75)),
            "p90": float(series.quantile(0.90)),
            "std": float(series.std(ddof=0)),
        }
    return calibration


def evaluate_model(model, x_train: pd.DataFrame, x_test: pd.DataFrame, y_train: pd.DataFrame, y_test: pd.DataFrame) -> tuple[object, dict]:
    model.fit(x_train, y_train)
    predictions = pd.DataFrame(model.predict(x_test), columns=EMOTION_COLUMNS, index=y_test.index).clip(0.0, 1.0)

    overall_r2 = float(r2_score(y_test, predictions, multioutput="uniform_average"))
    overall_mae = float(mean_absolute_error(y_test, predictions))
    per_emotion_r2 = {
        emotion: float(r2_score(y_test[emotion], predictions[emotion]))
        for emotion in EMOTION_COLUMNS
    }
    per_emotion_mae = {
        emotion: float(mean_absolute_error(y_test[emotion], predictions[emotion]))
        for emotion in EMOTION_COLUMNS
    }

    metrics = {
        "overall_r2": overall_r2,
        "overall_mae": overall_mae,
        "per_emotion_r2": per_emotion_r2,
        "per_emotion_mae": per_emotion_mae,
    }
    return model, metrics


def train_best_model(x: pd.DataFrame, y: pd.DataFrame) -> tuple[object, dict]:
    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=42,
    )

    candidate_models = {
        "random_forest": RandomForestRegressor(
            n_estimators=400,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=1,
        ),
        "extra_trees": ExtraTreesRegressor(
            n_estimators=500,
            min_samples_leaf=1,
            random_state=42,
            n_jobs=1,
        ),
    }

    best_name = ""
    best_model = None
    best_metrics = None

    for name, candidate in candidate_models.items():
        fitted_model, metrics = evaluate_model(candidate, x_train, x_test, y_train, y_test)
        print(f"{name} overall_r2={metrics['overall_r2']:.4f} overall_mae={metrics['overall_mae']:.4f}")
        if best_metrics is None or metrics["overall_r2"] > best_metrics["overall_r2"]:
            best_name = name
            best_model = fitted_model
            best_metrics = metrics

    best_metrics["selected_model"] = best_name
    return best_model, best_metrics


def main() -> None:
    df, feature_cols, extra_q_cols = load_and_clean_responses()
    targets = engineer_emotion_targets(df)

    clean_dataset = pd.concat([df[feature_cols], targets], axis=1)
    clean_dataset.to_csv(OUTPUT_DATA_PATH, index=False)
    print(f"Clean dataset saved to {OUTPUT_DATA_PATH}")

    model, metrics = train_best_model(clean_dataset[feature_cols], clean_dataset[EMOTION_COLUMNS])
    calibration = build_calibration(clean_dataset[EMOTION_COLUMNS])

    bundle = {
        "model": model,
        "feature_columns": feature_cols,
        "emotion_names": EMOTION_COLUMNS,
        "calibration": calibration,
        "metrics": metrics,
        "formula_version": "v2_reverse_scored_targets",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "ignored_extra_question_columns": extra_q_cols,
    }

    joblib.dump(model, MODEL_PATH)
    joblib.dump(bundle, MODEL_BUNDLE_PATH)
    METRICS_PATH.write_text(json.dumps(bundle["metrics"], indent=2), encoding="utf-8")

    print(f"Model saved to {MODEL_PATH}")
    print(f"Model bundle saved to {MODEL_BUNDLE_PATH}")
    print(f"Metrics saved to {METRICS_PATH}")
    print(f"Selected model: {metrics['selected_model']}")
    print(f"Validation R^2 score: {metrics['overall_r2']:.4f}")
    print(f"Validation MAE: {metrics['overall_mae']:.4f}")


if __name__ == "__main__":
    main()
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

X = df[q_cols]
y = df[emotion_columns]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)

model.fit(X_train, y_train)

y_pred = model.predict(X_test)

mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print("MAE:", mae)
print("R2 Score:", r2)