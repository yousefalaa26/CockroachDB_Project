
import psycopg

from app.services.retry import run_transaction_with_retry


attempts = 0


def fake_operation(conn):
    global attempts
    attempts += 1

    print(f"Attempt: {attempts}")

    if attempts < 3:
        raise psycopg.errors.SerializationFailure(
            "Simulated serialization failure"
        )

    return "Success"


result = run_transaction_with_retry(fake_operation)

print("Result:", result)
print("Total attempts:", attempts)
