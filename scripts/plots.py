from pathlib import Path
import argparse

import matplotlib.pyplot as plt
import pandas as pd

DEFAULT_DATASET = Path(r"D:\MOODMATE\emotion-chat\src\backend\model\clean_emotion_data.csv")
DEFAULT_OUTPUT_DIR = Path(r"D:\MOODMATE\analytics_output")
QUESTION_COLUMNS = [f"q{i}" for i in range(1, 31)]
EMOTION_COLUMNS = [
    "stress", "anxiety", "sadness", "anger", "loneliness", "overwhelm",
    "boredom", "calm", "confidence", "hope",
    "fear", "guilt", "shame", "frustration", "excitement", "gratitude",
]
EMOTION_COLORS = {
    "stress": "#f97316",
    "anxiety": "#f59e0b",
    "sadness": "#60a5fa",
    "anger": "#ef4444",
    "loneliness": "#8b5cf6",
    "overwhelm": "#fb7185",
    "boredom": "#94a3b8",
    "calm": "#14b8a6",
    "confidence": "#22c55e",
    "hope": "#84cc16",
    "fear": "#7c3aed",
    "guilt": "#a78bfa",
    "shame": "#c084fc",
    "frustration": "#f43f5e",
    "excitement": "#eab308",
    "gratitude": "#10b981",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate analysis plots for the MoodMate dataset.")
    parser.add_argument(
        "--data",
        default=str(DEFAULT_DATASET),
        help="Path to the CSV dataset to analyze.",
    )
    parser.add_argument(
        "--out",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory where plots will be saved.",
    )
    return parser.parse_args()


def load_dataset(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"Dataset not found: {csv_path}")

    df = pd.read_csv(csv_path)
    missing_questions = [column for column in QUESTION_COLUMNS if column not in df.columns]
    missing_emotions = [column for column in EMOTION_COLUMNS if column not in df.columns]

    if missing_questions:
        raise ValueError(f"Dataset is missing question columns: {missing_questions}")
    if missing_emotions:
        raise ValueError(f"Dataset is missing emotion columns: {missing_emotions}")

    return df


def save_plot(output_dir: Path, filename: str) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(output_dir / filename, dpi=200, bbox_inches="tight")
    plt.close()


def plot_emotion_distributions(df: pd.DataFrame, output_dir: Path) -> None:
    fig, axes = plt.subplots(4, 4, figsize=(16, 12))
    for axis, emotion in zip(axes.flatten(), EMOTION_COLUMNS):
        axis.hist(df[emotion], bins=12, color=EMOTION_COLORS[emotion], edgecolor="white", alpha=0.9)
        axis.set_title(emotion.title())
        axis.set_xlabel("Score")
        axis.set_ylabel("Count")
    save_plot(output_dir, "emotion_distributions.png")


def plot_average_emotions(df: pd.DataFrame, output_dir: Path) -> None:
    averages = df[EMOTION_COLUMNS].mean().sort_values(ascending=False)
    plt.figure(figsize=(12, 6))
    plt.bar(
        averages.index.str.title(),
        averages.values,
        color=[EMOTION_COLORS[name] for name in averages.index],
    )
    plt.title("Average Emotion Scores")
    plt.xlabel("Emotion")
    plt.ylabel("Average Score")
    plt.xticks(rotation=35, ha="right")
    save_plot(output_dir, "average_emotions.png")


def plot_emotion_correlation(df: pd.DataFrame, output_dir: Path) -> None:
    corr = df[EMOTION_COLUMNS].corr()
    plt.figure(figsize=(13, 10))
    plt.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    plt.colorbar(label="Correlation")
    plt.xticks(range(len(EMOTION_COLUMNS)), [name.title() for name in EMOTION_COLUMNS], rotation=45, ha="right")
    plt.yticks(range(len(EMOTION_COLUMNS)), [name.title() for name in EMOTION_COLUMNS])
    plt.title("Emotion Correlation Heatmap")
    save_plot(output_dir, "emotion_correlation_heatmap.png")


def plot_question_correlation(df: pd.DataFrame, output_dir: Path) -> None:
    corr = df[QUESTION_COLUMNS].corr()
    plt.figure(figsize=(14, 11))
    plt.imshow(corr, cmap="viridis", vmin=-1, vmax=1)
    plt.colorbar(label="Correlation")
    plt.xticks(range(len(QUESTION_COLUMNS)), QUESTION_COLUMNS, rotation=45, ha="right")
    plt.yticks(range(len(QUESTION_COLUMNS)), QUESTION_COLUMNS)
    plt.title("Question Correlation Heatmap")
    save_plot(output_dir, "question_correlation_heatmap.png")


def plot_top_emotion_counts(df: pd.DataFrame, output_dir: Path) -> None:
    dominant = df[EMOTION_COLUMNS].idxmax(axis=1).value_counts().sort_values(ascending=False)
    plt.figure(figsize=(11, 6))
    plt.bar(
        dominant.index.str.title(),
        dominant.values,
        color=[EMOTION_COLORS[name] for name in dominant.index],
    )
    plt.title("Dominant Emotion Count Across Responses")
    plt.xlabel("Dominant Emotion")
    plt.ylabel("Number of Responses")
    plt.xticks(rotation=35, ha="right")
    save_plot(output_dir, "dominant_emotion_counts.png")


def plot_question_means(df: pd.DataFrame, output_dir: Path) -> None:
    means = df[QUESTION_COLUMNS].mean()
    plt.figure(figsize=(14, 6))
    plt.plot(QUESTION_COLUMNS, means.values, marker="o", linewidth=2, color="#38bdf8")
    plt.title("Average Survey Score Per Question")
    plt.xlabel("Question")
    plt.ylabel("Average Score")
    plt.grid(alpha=0.25)
    save_plot(output_dir, "question_mean_profile.png")


def main() -> None:
    args = parse_args()
    data_path = Path(args.data)
    output_dir = Path(args.out)

    df = load_dataset(data_path)

    print(f"Loaded dataset: {data_path}")
    print(f"Rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")
    print("\nEmotion summary:")
    print(df[EMOTION_COLUMNS].describe().round(3))

    plot_emotion_distributions(df, output_dir)
    plot_average_emotions(df, output_dir)
    plot_emotion_correlation(df, output_dir)
    plot_question_correlation(df, output_dir)
    plot_top_emotion_counts(df, output_dir)
    plot_question_means(df, output_dir)

    print(f"\nSaved plots to: {output_dir}")
    print("Generated files:")
    for plot_file in sorted(output_dir.glob("*.png")):
        print(f"- {plot_file.name}")


if __name__ == "__main__":
    main()

