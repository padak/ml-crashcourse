# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Event Scout** - A web application for automated B2B conference/summit research. Users enter criteria (topic, region, timeframe, persona, sponsor) and the app performs AI-powered internet research via Perplexity API, displaying structured event results.

## Tech Stack

- **Backend:** FastAPI (Python), SQLite (aiosqlite), SSE for real-time progress
- **Frontend:** React 18, TypeScript, Tailwind CSS, React Query
- **Search:** Perplexity Sonar Pro API with modular SearchProvider abstraction
- **Date parsing:** dateparser library for natural language dates

## Project Structure

```
backend/           # FastAPI application
  app/
    api/routes/    # search.py, events.py, health.py
    core/          # config.py, logging.py
    db/            # database.py, models.py, repository.py
    services/      # search module, date parser, event processor
frontend/          # React SPA
  src/
    components/    # SearchForm, SearchProgress, EventsTable, EventDetail
    hooks/         # useSearchStream.ts (SSE hook)
    api/           # API client
data/              # SQLite database (events.db)
```

## Commands

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Testing
```bash
cd backend && pytest
```

## Key Architecture Decisions

1. **Modular Search Provider** - `SearchProvider` interface allows swapping Perplexity for other providers
2. **SSE Streaming** - Real-time progress updates from backend to frontend via `/api/search/{id}/stream`
3. **Background Processing** - FastAPI BackgroundTasks for async search execution
4. **Rate Limiting** - MAX_QUERIES_PER_SEARCH=5, exponential backoff on 429 errors

## Environment Variables

```
PERPLEXITY_API_KEY   # Required
DATABASE_URL         # Default: ./data/events.db
LOG_LEVEL            # Default: INFO
CORS_ORIGINS         # Default: http://localhost:3000
MAX_QUERIES_PER_SEARCH  # Default: 5
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/search` | POST | Start event research (returns search_id) |
| `/api/search/{id}/stream` | GET | SSE endpoint for progress |
| `/api/events` | GET | List events (paginated) |
| `/api/events/{id}` | GET/DELETE | Event detail/deletion |
- mluv se mnou česky, do souborů na disku zapisuj věci (typicky plán) v angličtině