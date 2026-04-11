# MoodMate

MoodMate is a full-stack emotion-aware chat application built with React and FastAPI. It combines:

- an LLM layer for supportive conversation
- a survey-aligned machine learning pipeline for emotion prediction
- live dashboard analytics with trend tracking
- persistent storage for message and emotion history

The project is designed as a portfolio-quality applied ML system rather than a simple chatbot demo.

## What The System Does

For each user message, MoodMate:

1. sends the conversation context to Gemini
2. asks Gemini to infer structured `q1-q30` survey-style scores
3. feeds those scores into a trained tree-based emotion model
4. predicts 16 emotion intensities
5. stores message and emotion history in MySQL
6. updates the UI with live emotion bars, donut charts, and trend insights

## Emotion Labels

The current model predicts 16 emotions:

- stress
- anxiety
- sadness
- anger
- loneliness
- overwhelm
- boredom
- calm
- confidence
- hope
- fear
- guilt
- shame
- frustration
- excitement
- gratitude

## Model Summary

The current production model is an `ExtraTreesRegressor` trained on cleaned survey data with reverse-scored target engineering.

Current validation metrics:

- Overall `R^2`: `0.8117`
- Overall `MAE`: `0.0585`

Strongest predicted emotions by validation `R^2`:

- gratitude
- anxiety
- fear
- hope
- shame

Weakest predicted emotions by validation `R^2`:

- anger
- boredom
- stress

Model artifacts live in:

- `src/backend/model/emotion_model.pkl`
- `src/backend/model/emotion_model_bundle.joblib`
- `src/backend/model/emotion_model_metrics.json`

## Project Structure

```text
emotion-chat/
├─ public/
├─ src/
│  ├─ App.js
│  ├─ App.css
│  └─ backend/
│     ├─ main.py
│     ├─ data/
│     │  └─ Responses.csv
│     ├─ model/
│     │  ├─ clean_emotion_data.csv
│     │  ├─ emotion_model.pkl
│     │  ├─ emotion_model_bundle.joblib
│     │  ├─ emotion_model_metrics.json
│     │  └─ train_model.py
│     └─ services/
│        └─ emotion_services.py
├─ .env.example
├─ .gitattributes
├─ .gitignore
└─ README.md
```

## Setup

### 1. Frontend

```powershell
cd D:\MOODMATE\emotion-chat
npm install
npm start
```

### 2. Backend

Install Python dependencies:

```powershell
cd D:\MOODMATE\emotion-chat\src\backend
pip install -r requirements.txt
```

Start the API:

```powershell
uvicorn main:app --reload
```

### 3. Environment Variables

Do not hardcode secrets in the repo.

Use `.env` locally or set values in PowerShell:

```powershell
$env:GEMINI_API_KEY="your_primary_gemini_key"
$env:GEMINI_API_KEY_BACKUP="your_backup_gemini_key"
$env:GEMINI_MODEL="gemini-2.5-flash"
$env:GEMINI_FALLBACK_MODEL="gemini-2.5-flash-lite"
$env:GEMINI_FALLBACK_MODEL_2="gemini-2.0-flash"
$env:MYSQL_HOST="localhost"
$env:MYSQL_USER="root"
$env:MYSQL_PASSWORD="your_mysql_password"
$env:MYSQL_DATABASE="emotion_app"
```

## Diagnostics

Model diagnostics endpoint:

- `GET http://127.0.0.1:8000/diagnostics/model`

This exposes:

- selected model
- formula version
- model artifact info
- overall validation metrics
- strongest and weakest emotions by validation score

Each `/chat` response also returns a diagnostics payload with:

- inferred `q1-q30`
- Gemini analysis output
- raw model emotions
- adjusted emotions
- filtered emotions
- model source metadata

## Training And Reproducibility

To retrain the model:

```powershell
cd D:\MOODMATE\emotion-chat\src\backend\model
python train_model.py
```

This will regenerate:

- `clean_emotion_data.csv`
- `emotion_model.pkl`
- `emotion_model_bundle.joblib`
- `emotion_model_metrics.json`

## Dataset Plotting

To generate plots for the cleaned dataset:

```powershell
python D:\MOODMATE\plots.py
```

Plots are saved to:

- `D:\MOODMATE\plots_output`

## Notes On Large Files

The model artifacts are tracked with Git LFS rules via `.gitattributes` going forward.

If you want to fully clean old Git history and move existing model binaries into proper LFS-backed history, that requires a history rewrite and force-push. That is a separate cleanup step.

## Current Limitations

- The biggest remaining uncertainty is the Gemini text-to-`q1-q30` conversion step.
- The ML model is stronger than before, but some emotions such as `anger` and `boredom` remain harder to predict.
- The app depends on Gemini availability and quota unless a secondary provider is added later.

## Why This Project Is Valuable

This repository demonstrates:

- applied NLP system design
- feature engineering from behavioral survey data
- model training and evaluation
- ML + LLM hybrid pipelines
- production-style fallback handling
- dashboard-driven analytics UX
- secure secret handling
- end-to-end full-stack delivery
