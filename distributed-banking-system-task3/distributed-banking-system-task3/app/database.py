
import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://root@localhost:26257/banking?sslmode=disable"
)


def get_connection():
    """Create a connection to CockroachDB through HAProxy."""
    return psycopg.connect(DATABASE_URL)


def check_database_connection():
    """Check database connectivity and return the account count."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM accounts")
            return cur.fetchone()[0]
