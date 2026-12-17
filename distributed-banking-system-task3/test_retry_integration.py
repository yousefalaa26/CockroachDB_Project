
import threading

from app.database import get_connection
from app.services.retry import run_transaction_with_retry

barrier = threading.Barrier(2)
results = []
lock = threading.Lock()


def test_retry(row_id):
    attempts = {"count": 0}

    def operation(conn):
        attempts["count"] += 1
        attempt = attempts["count"]

        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, active
                FROM serialization_retry_test
                ORDER BY id
                """
            )
            rows = cur.fetchall()

            print(
                f"Transaction {row_id}, "
                f"Attempt {attempt}: Read {rows}"
            )

            # Synchronize only the first attempt
            if attempt == 1:
                barrier.wait(timeout=15)

            cur.execute(
                """
                UPDATE serialization_retry_test
                SET active = false
                WHERE id = %s
                """,
                (row_id,)
            )

        return f"Transaction {row_id} completed"

    try:
        result = run_transaction_with_retry(operation)

        message = (
            f"{result} | Total attempts: {attempts['count']}"
        )

    except Exception as exc:
        message = (
            f"Transaction {row_id} failed: {exc} "
            f"| Attempts: {attempts['count']}"
        )

    with lock:
        results.append(message)
        print(message)


# Reset test data
with get_connection() as conn:
    conn.execute(
        """
        UPDATE serialization_retry_test
        SET active = true
        """
    )

print("Test data reset successfully!")

threads = [
    threading.Thread(target=test_retry, args=(1,)),
    threading.Thread(target=test_retry, args=(2,))
]

for thread in threads:
    thread.start()

for thread in threads:
    thread.join()

print("\nFINAL RESULTS")

for result in results:
    print(result)

with get_connection() as conn:
    rows = conn.execute(
        """
        SELECT id, active
        FROM serialization_retry_test
        ORDER BY id
        """
    ).fetchall()

    print("\nFinal database state:", rows)
