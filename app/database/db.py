import sqlite3
from contextlib import contextmanager
from config import DB_NAME
from app.utils.logger import setup_logger

logger = setup_logger()

@contextmanager
def get_db_connection():
    try:
        conn = sqlite3.connect(DB_NAME)
        yield conn
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        raise
    finally:
        conn.commit()
        conn.close()