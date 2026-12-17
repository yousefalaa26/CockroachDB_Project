
from app.schemas import UserCreate
from app.services.retry import run_transaction_with_retry


def create_user(user: UserCreate):
    """Create a new banking system user."""

    query = """
        INSERT INTO users (
            full_name,
            email,
            phone
        )
        VALUES (%s, %s, %s)
        RETURNING
            user_id,
            full_name,
            email,
            phone,
            status,
            created_at
    """

    def operation(conn):
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    user.full_name,
                    str(user.email),
                    user.phone
                )
            )

            result = cur.fetchone()

            return {
                "user_id": str(result[0]),
                "full_name": result[1],
                "email": result[2],
                "phone": result[3],
                "status": result[4],
                "created_at": result[5].isoformat()
            }

    return run_transaction_with_retry(operation)
