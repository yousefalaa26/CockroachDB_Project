
from app.database import get_connection
from app.schemas import AccountCreate


def create_account(account: AccountCreate):
    """
    Create a new bank account in CockroachDB.
    The initial balance and current balance start equally.
    """

    query = """
        INSERT INTO accounts (
            user_id,
            account_number,
            currency,
            opening_balance,
            balance
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING
            account_id,
            user_id,
            account_number,
            currency,
            opening_balance,
            balance,
            status,
            created_at
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    account.user_id,
                    account.account_number,
                    account.currency,
                    account.opening_balance,
                    account.opening_balance
                )
            )

            result = cur.fetchone()

            return {
                "account_id": str(result[0]),
                "user_id": str(result[1]),
                "account_number": result[2],
                "currency": result[3],
                "opening_balance": str(result[4]),
                "balance": str(result[5]),
                "status": result[6],
                "created_at": result[7].isoformat()
            }


def get_account(account_id: str):
    """Retrieve a bank account by its UUID."""

    query = """
        SELECT
            account_id,
            user_id,
            account_number,
            currency,
            opening_balance,
            balance,
            status,
            created_at
        FROM accounts
        WHERE account_id = %s
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (account_id,))
            result = cur.fetchone()

            if result is None:
                return None

            return {
                "account_id": str(result[0]),
                "user_id": str(result[1]),
                "account_number": result[2],
                "currency": result[3],
                "opening_balance": str(result[4]),
                "balance": str(result[5]),
                "status": result[6],
                "created_at": result[7].isoformat()
            }

def get_account_balance(account_id: str):
    """Retrieve the current balance of an account."""

    query = """
        SELECT account_id, balance, currency, status
        FROM accounts
        WHERE account_id = %s
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (account_id,))
            result = cur.fetchone()

            if result is None:
                return None

            return {
                "account_id": str(result[0]),
                "balance": str(result[1]),
                "currency": result[2],
                "status": result[3]
            }

from decimal import Decimal
from app.schemas import MoneyOperation


def deposit_money(operation: MoneyOperation):
    """Deposit money into an active bank account."""

    query = """
        UPDATE accounts
        SET
            balance = balance + %s,
            updated_at = now()
        WHERE account_id = %s
          AND status = 'active'
        RETURNING account_id, balance, currency, status
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (operation.amount, operation.account_id)
            )
            result = cur.fetchone()

            if result is None:
                return None

            return {
                "account_id": str(result[0]),
                "balance": str(result[1]),
                "currency": result[2],
                "status": result[3]
            }

def withdraw_money(operation: MoneyOperation):
    """Withdraw money if the account has sufficient balance."""

    query = """
        UPDATE accounts
        SET
            balance = balance - %s,
            updated_at = now()
        WHERE account_id = %s
          AND status = 'active'
          AND balance >= %s
        RETURNING account_id, balance, currency, status
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    operation.amount,
                    operation.account_id,
                    operation.amount
                )
            )

            result = cur.fetchone()

            if result is None:
                return None

            return {
                "account_id": str(result[0]),
                "balance": str(result[1]),
                "currency": result[2],
                "status": result[3]
            }