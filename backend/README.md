# Research Report Workstation - Backend

FastAPI backend for the Research Report Workstation application.

## Setup

### Prerequisites

- Python 3.10+
- PostgreSQL 15+ with pgvector extension
- Redis (for Celery)

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
```

3. Start PostgreSQL and Redis using Docker:
```bash
docker-compose up -d
```

4. Initialize database:
```bash
alembic upgrade head
```

### Running the Application

Development mode:
```bash
uvicorn app.main:app --reload
```

Or using Python:
```bash
python -m app.main
```

The API will be available at http://localhost:8000

API documentation: http://localhost:8000/docs

## Project Structure

```
backend/
├── app/
│   ├── api/
│   │   ├── routes/      # API route handlers
│   │   └── deps.py      # Dependencies
│   ├── core/
│   │   ├── config.py    # Configuration
│   │   └── database.py  # Database setup
│   ├── models/          # SQLAlchemy models
│   ├── services/        # Business logic services
│   ├── tasks/           # Celery tasks
│   └── main.py          # FastAPI application
├── alembic/             # Database migrations
├── requirements.txt
└── .env
```

## API Endpoints

### Reports
- `GET /api/reports` - List reports
- `GET /api/reports/{id}` - Get report details
- `GET /api/reports/{id}/content` - Get report content
- `POST /api/reports/{id}/translate` - Translate report

### Search
- `GET /api/search` - Search reports

### Chat
- `POST /api/chat/sessions` - Create chat session
- `GET /api/chat/sessions/{id}/messages` - Get messages
- `POST /api/chat/sessions/{id}/messages` - Send message

### Batch
- `POST /api/batch/ingest-folder` - Process folder
- `GET /api/batch/jobs/{id}` - Get job status

## Database Migrations

Create a new migration:
```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:
```bash
alembic upgrade head
```

Rollback:
```bash
alembic downgrade -1
```
