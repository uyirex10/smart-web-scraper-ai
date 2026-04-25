from app.database.db import get_db_connection
from app.utils.logger import setup_logger

logger = setup_logger()


def fetch_pending_items(limit):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id, content FROM scraped_content
                WHERE status = 'pending'
                LIMIT ?
            """, (limit,))

            items = cursor.fetchall()
            logger.info(f"Fetched {len(items)} pending items")
            return items

    except Exception as e:
        logger.error(f"Error fetching items: {e}")
        return []