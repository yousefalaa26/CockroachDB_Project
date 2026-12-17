import hashlib
import json

from decimal import Decimal
from psycopg.types.json import Jsonb

from app.database import get_connection
from app.services.retry import run_transaction_with_retry


def create_request_hash(transfer):
    """Create a hash to identify the transfer request."""

    request_data = {
        "user_id": transfer.user_id,
        "from_account_id": transfer.from_account_id,
        "to_account_id": transfer.to_account_id,
        "amount": str(transfer.amount),
        "currency": transfer.currency
    }

    request_text = json.dumps(
        request_data,
        sort_keys=True
    )

    return hashlib.sha256(
        request_text.encode()
    ).hexdigest()

def save_idempotency_result(
    conn,
    user_id,
    idempotency_key,
    request_hash,
    transaction_id,
    response_body
):
    """Save the completed transfer response for future retries."""

    query = """
        UPDATE idempotency_keys
        SET
            status = 'completed',
            transaction_id = %s,
            response_code = 200,
            response_body = %s
        WHERE user_id = %s
          AND idempotency_key = %s
          AND request_hash = %s
    """

    with conn.cursor() as cur:
        cur.execute(
            query,
            (
                transaction_id,
                Jsonb(response_body),
                user_id,
                idempotency_key,
                request_hash
            )
        )
def validate_transfer(conn, transfer):
    """Validate both accounts before transferring money."""

    query = """
        SELECT account_id, user_id, balance, currency, status
        FROM accounts
        WHERE account_id IN (%s, %s)
        ORDER BY account_id
        FOR UPDATE
    """

    with conn.cursor() as cur:
        cur.execute(
            query,
            (
                transfer.from_account_id,
                transfer.to_account_id
            )
        )

        accounts = cur.fetchall()

    if len(accounts) != 2:
        raise ValueError("One or both accounts do not exist")

    accounts_by_id = {
        str(account[0]): account
        for account in accounts
    }

    sender = accounts_by_id.get(transfer.from_account_id)
    receiver = accounts_by_id.get(transfer.to_account_id)

    if sender is None or receiver is None:
        raise ValueError("Invalid account IDs")

    if str(sender[1]) != transfer.user_id:
        raise ValueError("Sender does not belong to this user")

    if sender[4] != "active" or receiver[4] != "active":
        raise ValueError("Both accounts must be active")

    if sender[3] != receiver[3] or sender[3] != transfer.currency:
        raise ValueError("Currency mismatch")

    if sender[0] == receiver[0]:
        raise ValueError("Cannot transfer to the same account")

    if sender[2] < transfer.amount:
        raise ValueError("Insufficient balance")

    return sender, receiver

def update_transfer_balances(conn, transfer):
    """Debit the sender and credit the receiver."""

    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE accounts
            SET balance = balance - %s,
                updated_at = now()
            WHERE account_id = %s
              AND status = 'active'
              AND balance >= %s
            RETURNING balance
            """,
            (
                transfer.amount,
                transfer.from_account_id,
                transfer.amount
            )
        )

        sender_result = cur.fetchone()

        if sender_result is None:
            raise ValueError("Insufficient balance or inactive sender")

        cur.execute(
            """
            UPDATE accounts
            SET balance = balance + %s,
                updated_at = now()
            WHERE account_id = %s
              AND status = 'active'
            RETURNING balance
            """,
            (
                transfer.amount,
                transfer.to_account_id
            )
        )

        receiver_result = cur.fetchone()

        if receiver_result is None:
            raise ValueError("Receiver account is inactive")

        return sender_result[0], receiver_result[0]


def create_transaction_record(conn, transfer):
    """Record the completed transfer in the transactions table."""

    query = """
        INSERT INTO transactions (
            from_account_id,
            to_account_id,
            amount,
            currency,
            status,
            description
        )
        VALUES (%s, %s, %s, %s, 'completed', %s)
        RETURNING transaction_id
    """

    with conn.cursor() as cur:
        cur.execute(
            query,
            (
                transfer.from_account_id,
                transfer.to_account_id,
                transfer.amount,
                transfer.currency,
                transfer.description
            )
        )

        result = cur.fetchone()

        return str(result[0])

def execute_transfer(conn, transfer):
    """Execute an idempotent bank transfer."""

    request_hash = create_request_hash(transfer)

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO idempotency_keys (
                user_id,
                idempotency_key,
                request_hash,
                status
            )
            VALUES (%s, %s, %s, 'in_progress')
            ON CONFLICT (user_id, idempotency_key) DO NOTHING
            """,
            (transfer.user_id, transfer.idempotency_key, request_hash)
        )

        cur.execute(
            """
            SELECT request_hash, status, response_body
            FROM idempotency_keys
            WHERE user_id = %s
              AND idempotency_key = %s
            FOR UPDATE
            """,
            (transfer.user_id, transfer.idempotency_key)
        )

        existing = cur.fetchone()

    if existing[0] != request_hash:
        raise ValueError("Idempotency key already used with different data")

    if existing[1] == "completed":
        return existing[2]

    if existing[1] != "in_progress":
        raise ValueError("Transfer request cannot be processed")

    validate_transfer(conn, transfer)

    update_transfer_balances(conn, transfer)

    transaction_id = create_transaction_record(conn, transfer)

    response = {
        "transaction_id": transaction_id,
        "from_account_id": transfer.from_account_id,
        "to_account_id": transfer.to_account_id,
        "amount": str(transfer.amount),
        "currency": transfer.currency,
        "status": "completed"
    }

    save_idempotency_result(
        conn,
        transfer.user_id,
        transfer.idempotency_key,
        request_hash,
        transaction_id,
        response
    )

    return response


def transfer_money(transfer):
    """Run the complete transfer with serialization retries."""

    return run_transaction_with_retry(
        lambda conn: execute_transfer(conn, transfer)
    )
def get_account_transactions(account_id: str):
    """Get all transactions related to a bank account."""

    query = """
        SELECT
            transaction_id,
            from_account_id,
            to_account_id,
            amount,
            currency,
            status,
            description,
            created_at
        FROM transactions
        WHERE from_account_id = %s
           OR to_account_id = %s
        ORDER BY created_at DESC
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (account_id, account_id))
            results = cur.fetchall()

            return [
                {
                    "transaction_id": str(row[0]),
                    "from_account_id": str(row[1]),
                    "to_account_id": str(row[2]),
                    "amount": str(row[3]),
                    "currency": row[4],
                    "status": row[5],
                    "description": row[6],
                    "created_at": row[7].isoformat()
                }
                for row in results
            ]