# MoodMate

MoodMate is a React + FastAPI chat app that uses Gemini for emotionally aware conversations.

## Secure Setup

Do not store API keys directly in the codebase.

1. Copy `.env.example` for reference, or set the variables directly in PowerShell before starting the backend.
2. Set your Gemini keys:

```powershell
$env:GEMINI_API_KEY="your_primary_gemini_key"
$env:GEMINI_API_KEY_BACKUP="your_backup_gemini_key"
$env:GEMINI_MODEL="gemini-2.5-flash"
$env:GEMINI_FALLBACK_MODEL="gemini-2.5-flash-lite"
$env:GEMINI_FALLBACK_MODEL_2="gemini-2.0-flash"
```

## Run The App

Frontend:

```powershell
npm start
```

Backend:

```powershell
cd src\backend
uvicorn main:app --reload
```

## Notes

- The backend tries the primary Gemini key first, then the backup Gemini key if needed.
- The backend also tries fallback Gemini models when the main model is temporarily unavailable.
- If both keys are exhausted or Gemini is unavailable, the app returns a safe fallback message instead of crashing.
