# MoodMate

MoodMate is an emotion-tracking conversation companion built with React, FastAPI, Gemini, and Scikit-learn.

It combines an LLM conversational layer with a machine learning regression pipeline to estimate granular emotional states from conversational context in real time.

---

## Architecture Overview

```mermaid
graph TD
    User([User]) -->|Inputs Message| Frontend[React SPA]
    Frontend -->|POST /chat| Backend[FastAPI Backend]
    Backend -->|Context & Survey Prompt| Gemini[Gemini LLM]
    Gemini -->|Reply & Q1-Q30 Scores| Backend
    Backend -->|Feature Vector| ML[ExtraTrees Regression Model]
    ML -->|16 Emotion Dimensions| Calibration[Emotion Normalizer & Rebalancer]
    Calibration -->|Aggregated Metrics| DB[(MySQL Database)]
    Calibration -->|Dashboard State| Frontend
    Frontend -->|Visual Telemetry & Response| User
```

1. **User Check-in**: The user shares thoughts or daily reflections through the chat interface.
2. **LLM Orchestration**: Gemini evaluates the input and conversation history to construct an empathetic response while scoring 30 psychological survey indicators (`q1` through `q30`).
3. **ML Inference**: An `ExtraTreesRegressor` model evaluates the 30 survey features to predict intensities across 16 emotional dimensions.
4. **Calibration & Rebalancing**: Raw model outputs are normalized against baseline distributions and rebalanced against conversational hints.
5. **Telemetry & Persistence**: Chat turns and emotional history are persisted in MySQL, and live telemetry is sent back to the React UI for real-time visualization.

---

## Repository Structure

```text
MOODMATE/
├── frontend/                  # React single-page application
│   ├── public/                # Static assets, HTML template, manifest
│   ├── src/
│   │   ├── components/        # Modular UI components
│   │   │   ├── ChatPanel.jsx
│   │   │   ├── DashboardPanel.jsx
│   │   │   ├── EmotionCard.jsx
│   │   │   ├── MessageBubble.jsx
│   │   │   ├── TopEmotionsPanel.jsx
│   │   │   ├── Sidebar.js
│   │   │   ├── Insights.js
│   │   │   ├── Journey.js
│   │   │   └── Onboarding.js
│   │   ├── hooks/
│   │   │   └── useDashboard.js # Interpolation & telemetry state hook
│   │   ├── App.js
│   │   ├── App.css
│   │   ├── index.js
│   │   └── index.css          # Design system tokens & base typography
│   └── package.json
│
├── backend/                   # FastAPI REST API & ML services
│   ├── main.py                # App configuration, middleware & router inclusion
│   ├── database.py            # MySQL database connection & migrations
│   ├── models.py              # Pydantic schemas
│   ├── prompts.py             # System prompts, survey maps & schema definitions
│   ├── requirements.txt       # Pinned backend dependencies
│   ├── routers/
│   │   ├── auth.py            # User authentication & onboarding
│   │   ├── chat.py            # Chat interaction & emotion processing endpoint
│   │   ├── dashboard.py       # Historical insights & daily calendar endpoints
│   │   └── diagnostics.py     # Model diagnostics & health metrics
│   ├── services/
│   │   ├── chat_service.py    # LLM queries, fallback logic & dashboard aggregation
│   │   └── emotion_services.py# ML bundle loader & model inference
│   └── model/                 # Serialized ML artifacts & training script
│       ├── emotion_model_bundle.joblib
│       ├── emotion_model_metrics.json
│       └── train_model.py
│
├── scripts/                   # Data processing and evaluation scripts
├── .env.example               # Example environment configuration
├── .gitignore
└── README.md
```

---

## Setup & Local Development

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm
- MySQL Server (optional for local guest testing; required for full historical persistence)

### 1. Environment Configuration

Copy `.env.example` to `.env` in the project root:

```bash
cp .env.example .env
```

Set your configuration values:

```env
GEMINI_API_KEY="your_gemini_api_key"
GEMINI_API_KEY_BACKUP="your_backup_gemini_key"
GEMINI_MODEL="gemini-2.5-flash"
GEMINI_FALLBACK_MODEL="gemini-2.5-flash-lite"
GEMINI_FALLBACK_MODEL_2="gemini-2.0-flash"

MYSQL_HOST="localhost"
MYSQL_USER="root"
MYSQL_PASSWORD="your_mysql_password"
MYSQL_DATABASE="emotion_app"
```

### 2. Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The API will run at `http://localhost:8000`. Test the health endpoint at:
`http://localhost:8000/health`

### 3. Frontend Setup

In a separate terminal:

```bash
cd frontend
npm install
npm start
```

The application will open at `http://localhost:3000`.

---

## Machine Learning Pipeline

- **Target Dimensions (16)**: `stress`, `anxiety`, `sadness`, `anger`, `loneliness`, `overwhelm`, `boredom`, `calm`, `confidence`, `hope`, `fear`, `guilt`, `shame`, `frustration`, `excitement`, `gratitude`.
- **Feature Vector (30)**: Survey questions `q1` through `q30` inferred by the LLM on a 1.0 to 5.0 scale.
- **Model Type**: Multi-output `ExtraTreesRegressor` bundled with metadata in `backend/model/emotion_model_bundle.joblib`.

### Retraining the Model

To retrain the ML model on updated response data:

```bash
cd backend/model
python train_model.py
```

### Model Diagnostics

To inspect the loaded model metadata and validation metrics:

```bash
curl http://localhost:8000/diagnostics/model
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/chat` | Processes conversation turn, runs ML inference, returns reply + telemetry |
| `POST` | `/login` | Authenticates or registers a user name |
| `GET` | `/insights/{user_id}` | Aggregated monthly emotion averages and trend data |
| `GET` | `/journey/{user_id}` | Calendar map of daily dominant emotions |
| `GET` | `/journey/{user_id}/{date}` | Transcript and emotion metrics for a specific date |
| `GET` | `/diagnostics/model` | ML model validation metrics and calibration metadata |
| `GET` | `/health` | Service health status |

---

## Design System

The frontend uses standard Vanilla CSS with custom property tokens defined in `frontend/src/index.css`:
- **Typography**: `Manrope` for UI copy; `JetBrains Mono` for telemetry values and numbers.
- **Spacing Scale**: 4px, 8px, 16px, 24px, 32px, 48px, 64px.
- **Color Tokens**: Semantic role-based tokens (`--color-bg`, `--color-surface`, `--color-accent`, etc.) and mapped emotion category colors.
