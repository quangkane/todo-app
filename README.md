# Todo App

FastAPI todo application with authentication, Jinja2 templates, SQLAlchemy, and Alembic migrations.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Configure PostgreSQL connection in `TodoApp/database.py`, then run:

```bash
uvicorn TodoApp.main:app --reload
```

Open http://127.0.0.1:8000 and API docs at http://127.0.0.1:8000/docs

## Tests

```bash
pytest TodoApp/test
```
