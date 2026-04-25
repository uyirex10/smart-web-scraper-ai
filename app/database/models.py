from app.database.db import get_db_connection
from app.utils.logger import setup_logger

logger = setup_logger()

def create_tables():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS scraped_content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT,
                title TEXT,
                content TEXT,
                content_hash TEXT UNIQUE,
                status TEXT DEFAULT 'pending',
                retry_count INTEGER DEFAULT 0,
                last_error TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS analysis_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content_id INTEGER,
                summary TEXT,
                sentiment TEXT,
                insights TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(content_id) REFERENCES scraped_content(id)
            )
            """)

            logger.info("Tables created successfully")

    except Exception as e:
        logger.error(f"Error creating tables: {e}")