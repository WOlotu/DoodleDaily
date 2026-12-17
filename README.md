# DoodleDaily

A daily drawing-prompt app that tracks your streaks and shows your artistic progress over time.

**Stack:** React + TypeScript · Python FastAPI · SQLAlchemy · SQLite

## Running the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## Tests

```bash
cd backend && pytest -v
```

*Work in progress.*
