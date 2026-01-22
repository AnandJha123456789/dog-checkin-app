import os
import psycopg2
import logging
from psycopg2.extras import RealDictCursor

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST'),
            database=os.getenv('POSTGRES_DB'),
            user=os.getenv('POSTGRES_USER'),
            password=os.getenv('POSTGRES_PASSWORD'),
            port=os.getenv('DB_PORT')
        )
        return conn
    except psycopg2.OperationalError as e:
        logging.error(f"DB Connection Failed: {e}")
        return None

def get_db_cursor(conn):
    return conn.cursor(cursor_factory=RealDictCursor)