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
event-scout/
├── backend/           # FastAPI application
│   ├── app/
│   │   ├── api/routes/    # search.py, events.py, health.py
│   │   ├── core/          # config.py, logging.py
│   │   ├── db/            # database.py, models.py, repository.py
│   │   └── services/      # search module, date parser, event processor
│   ├── .venv/             # Python virtual environment
│   ├── requirements.txt
│   └── .env
├── frontend/          # React SPA
│   ├── src/
│   │   ├── components/    # SearchForm, SearchProgress, EventsTable, EventDetail
│   │   ├── hooks/         # useSearchStream.ts (SSE hook)
│   │   ├── pages/         # Home.tsx
│   │   ├── api/           # API client
│   │   └── types/         # TypeScript interfaces
│   └── package.json
├── data/              # SQLite database (events.db)
└── docs/plan.md       # Implementation plan with phase tracking
```

## Commands

### Backend
```bash
cd event-scout/backend
source .venv/bin/activate
uvicorn app.main:app --reload
# Runs on http://localhost:8000
```

### Frontend
```bash
cd event-scout/frontend
npm run dev
# Runs on http://localhost:5173
```

### Testing
```bash
cd event-scout/backend && pytest
```

## Key Architecture Decisions

1. **Modular Search Provider** - `SearchProvider` interface allows swapping Perplexity for other providers
2. **SSE Streaming** - Real-time progress updates from backend to frontend via `/api/search/{id}/stream`
3. **Background Processing** - FastAPI BackgroundTasks for async search execution
4. **Rate Limiting** - MAX_QUERIES_PER_SEARCH=5, exponential backoff on 429 errors

## Environment Variables

```
PERPLEXITY_API_KEY   # Required for search functionality
DATABASE_URL         # Default: sqlite+aiosqlite:///./data/events.db
LOG_LEVEL            # Default: INFO
LOG_FORMAT           # Default: json
CORS_ORIGINS         # Default: http://localhost:3000
MAX_QUERIES_PER_SEARCH  # Default: 5
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check with version |
| `/api/search` | POST | Start event research (returns search_id) |
| `/api/search/{id}/status` | GET | Get search status |
| `/api/search/{id}/stream` | GET | SSE endpoint for progress |
| `/api/events` | GET | List events (paginated) |
| `/api/events/{id}` | GET/DELETE | Event detail/deletion |

## Communication

- Mluv se mnou cesky, do souboru na disku zapisuj veci (typicky plan) v anglictine

---

## Technical Learnings (from implementation)

### Pydantic Settings with List Types

Pydantic Settings does NOT parse comma-separated strings as lists automatically. Use string type with a property converter:

```python
# WRONG - will fail with JSON decode error
CORS_ORIGINS: list[str] = ["http://localhost:3000"]

# CORRECT - use string and convert via property
CORS_ORIGINS: str = "http://localhost:3000"

@property
def cors_origins_list(self) -> list[str]:
    return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
```

### Async SQLite

Use `aiosqlite` for non-blocking database operations in FastAPI:
- Wrap in a Database class with connection management
- Use `row_factory = aiosqlite.Row` for dict-like access
- Always enable foreign keys: `PRAGMA foreign_keys = ON`

### Structured Logging

Use `python-json-logger` for JSON-formatted logs:
- Custom formatter adds request_id from context variables
- Use `contextvars.ContextVar` to propagate request_id across async calls
- Middleware sets request_id at start of each request

### Vite Proxy for API

Configure Vite to proxy API requests to backend:
```typescript
// vite.config.ts
server: {
  proxy: {
    '/api': 'http://localhost:8000'
  }
}
```

### React Query Setup

```typescript
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
});
```

## Development Workflow

1. **Plan is in `docs/plan.md`** - check progress and next phases there
2. **Use sub-agents for parallel work** - backend and frontend can be developed simultaneously
3. **Test backend via Swagger UI** at http://localhost:8000/docs
4. **Frontend health indicator** shows backend connection status

## Code Style

- Python: Type hints, async/await, Pydantic models
- TypeScript: Strict mode, interfaces for API responses
- No emojis in code unless explicitly requested
