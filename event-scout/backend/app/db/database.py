import aiosqlite
from pathlib import Path
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class Database:
    """Async SQLite database manager."""

    def __init__(self, db_url: str):
        # Extract file path from SQLite URL
        # Format: sqlite+aiosqlite:///./data/events.db
        self.db_path = db_url.replace("sqlite+aiosqlite:///", "")
        self._connection = None

    async def connect(self) -> aiosqlite.Connection:
        """Get or create database connection."""
        if self._connection is None:
            # Ensure parent directory exists
            db_file = Path(self.db_path)
            db_file.parent.mkdir(parents=True, exist_ok=True)

            self._connection = await aiosqlite.connect(self.db_path)
            # Enable foreign keys
            await self._connection.execute("PRAGMA foreign_keys = ON")
            await self._connection.commit()

        return self._connection

    async def close(self) -> None:
        """Close database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None

    async def execute(self, query: str, params: tuple = ()) -> aiosqlite.Cursor:
        """Execute a query."""
        conn = await self.connect()
        cursor = await conn.execute(query, params)
        await conn.commit()
        return cursor

    async def fetch_one(self, query: str, params: tuple = ()) -> dict | None:
        """Fetch one row."""
        conn = await self.connect()
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute(query, params)
        row = await cursor.fetchone()
        if row:
            return dict(row)
        return None

    async def fetch_all(self, query: str, params: tuple = ()) -> list[dict]:
        """Fetch all rows."""
        conn = await self.connect()
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute(query, params)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


# Global database instance
db = Database(settings.DATABASE_URL)


async def init_db() -> None:
    """Initialize database and create tables."""
    logger.info("Initializing database")

    # Create searches table
    await db.execute("""
        CREATE TABLE IF NOT EXISTS searches (
            id TEXT PRIMARY KEY,
            query TEXT NOT NULL,
            location TEXT,
            date_range TEXT,
            status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create events table
    await db.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY,
            search_id TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            location TEXT,
            start_date TEXT,
            end_date TEXT,
            url TEXT,
            source TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (search_id) REFERENCES searches(id) ON DELETE CASCADE
        )
    """)

    # Create index on search_id for faster queries
    await db.execute("""
        CREATE INDEX IF NOT EXISTS idx_events_search_id
        ON events(search_id)
    """)

    logger.info("Database initialized successfully")


async def get_db() -> Database:
    """Dependency to get database instance."""
    return db
