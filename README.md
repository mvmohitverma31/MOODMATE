# MoodMate

> A warm, private-feeling emotional companion for talking things through and noticing patterns over time.

MoodMate combines conversational AI with emotion analysis so the user can chat naturally, receive reflective replies, and review their emotional patterns without turning the experience into a spreadsheet.

![MoodMate chat experience](docs/screenshots/chat.png)

## What Is Here

- Sage and charcoal visual language with expressive display typography.
- A focused chat view where the conversation stays primary.
- A small sun mascot that introduces the first conversation, then gets out of the way.
- An optional **Mood read** panel for emotion dimensions and reflection signals.
- Persistent chat history backed by the API and browser storage fallback.
- Insights and Journey views for patterns and day-by-day emotional context.
- FastAPI endpoints for chat, emotion analysis, and dashboard data.

## Product Direction

MoodMate is intentionally not a dashboard made of nested cards. The interface uses a normal screen layout, restrained borders, soft sage space, and charcoal conversation surfaces so the product feels welcoming before it feels analytical.

## Architecture

```mermaid
flowchart LR
  User --> React[React SPA]
  React -->|POST /chat| API[FastAPI]
  API --> Gemini[Gemini response layer]
  API --> ML[Emotion regression pipeline]
  API --> DB[(MySQL)]
  API --> React
```

## Tech Stack

- **Frontend:** React, React Router, Lucide icons, CSS tokens
- **Backend:** FastAPI, Uvicorn, Pydantic
- **AI/ML:** Gemini, Scikit-learn, ExtraTrees regression
- **Data:** MySQL with startup migrations for message history

## Run Locally

### Frontend

```powershell
cd frontend
npm install
npm start
```

The frontend runs at `http://localhost:3000`.

### Backend

```powershell
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The API runs at `http://localhost:8000`.

### Environment

Configure the backend values required by your local setup, including Gemini credentials and MySQL connection details. Do not commit secrets or local `.env` files.

## API Surface

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/chat` | Send a message and receive a reflective reply plus emotion scores |
| `GET` | `/chat/{user_id}` | Load recent persisted messages for a conversation |
| `GET` | `/dashboard/{user_id}` | Load emotion dashboard data |
| `GET` | `/health` | Check API availability |

## Project Map

```text
MoodMate/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── ml_model.py
│   └── routers/
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       ├── App.js
│       └── index.css
├── docs/screenshots/
└── README.md
```

## Visual References

| Chat | Dashboard reference | Emotion state reference |
| --- | --- | --- |
| ![Chat](docs/screenshots/chat.png) | ![Dashboard](screenshots/dashbord.png) | ![Emotion state](screenshots/emotion_changing.png) |

## Notes

MoodMate is a reflective support tool, not a clinical mental-health provider. It should not be used for emergencies or as a replacement for professional care. If someone is in immediate danger, contact local emergency services.

## License

This project is currently private and has no published license.
