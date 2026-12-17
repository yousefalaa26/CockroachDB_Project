import time
import psycopg

from app.database import DATABASE_URL


MAX_RETRIES = 5
BASE_DELAY = 0.1


def run_transaction_with_retry(operation):
    """
    Retry the complete transaction when CockroachDB
    reports a serialization failure.
    """

    for attempt in range(MAX_RETRIES):
        try:
            with psycopg.connect(DATABASE_URL) as conn:
                return operation(conn)

        except psycopg.errors.SerializationFailure:
            if attempt == MAX_RETRIES - 1:
                raise

            delay = BASE_DELAY * (2 ** attempt)
            time.sleep(delay)