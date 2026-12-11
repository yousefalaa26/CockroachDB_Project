
import threading
import psycopg

from app.database import DATABASE_URL

barrier = threading.Barrier(2)
results = []
lock = threading.Lock()


def run_transaction(row_id):
    try:
        with psycopg.connect(DATABASE_URL) as conn:
            with conn.cursor() as cur:
                # Both transactions read the same initial state
                cur.execute(
                    "SELECT id, active FROM serialization_retry_test ORDER BY id"
                )
                rows = cur.fetchall()
                print(f"Transaction {row_id} read: {rows}")

                # Synchronize both transactions after reading
                barrier.wait()

                # Each transaction updates a different row
                cur.execute(
                    "UPDATE serialization_retry_test SET active = false WHERE id = %s",
                    (row_id,)
                )

            conn.commit()

        result = f"Transaction {row_id}: COMMITTED"

    except psycopg.errors.SerializationFailure as exc:
        result = f"Transaction {row_id}: SERIALIZATION FAILURE ({exc.sqlstate})"

    except Exception as exc:
        result = f"Transaction {row_id}: ERROR ({exc})"

    with lock:
        results.append(result)
        print(result)


threads = [
    threading.Thread(target=run_transaction, args=(1,)),
    threading.Thread(target=run_transaction, args=(2,))
]

for thread in threads:
    thread.start()

for thread in threads:
    thread.join()

print("\nFinal results:")
for result in results:
    print(result)
