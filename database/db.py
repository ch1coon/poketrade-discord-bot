import os
import psycopg2
from psycopg2.extras import DictCursor
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def get_db_connection():
    return psycopg2.connect(DATABASE_URL, cursor_factory=DictCursor)


def execute_query(query, params=None, fetch=False):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(query, params or ())

    if fetch:
        result = cur.fetchall()
    else:
        result = None

    conn.commit()
    cur.close()
    conn.close()

    return result
