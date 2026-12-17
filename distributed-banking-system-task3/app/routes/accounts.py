
from fastapi import APIRouter, HTTPException
from psycopg import Error

from app.schemas import AccountCreate
from app.services.account_service import (
    create_account,
    get_account,
    get_account_balance,
    deposit_money,
    withdraw_money

)
router = APIRouter(
    prefix="/accounts",
    tags=["Accounts"]
)


@router.post("/")
def create_new_account(account: AccountCreate):
    try:
        return create_account(account)

    except Error as error:
        if error.sqlstate == "23503":
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        if error.sqlstate == "23505":
            raise HTTPException(
                status_code=409,
                detail="Account number already exists"
            )

        raise HTTPException(
            status_code=500,
            detail="Database error"
        )

@router.get("/{account_id}")
def read_account(account_id: str):
    try:
        account = get_account(account_id)

        if account is None:
            raise HTTPException(
                status_code=404,
                detail="Account not found"
            )

        return account

    except HTTPException:
        raise

    except Error:
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )

@router.get("/{account_id}/balance")
def read_account_balance(account_id: str):
    try:
        balance = get_account_balance(account_id)

        if balance is None:
            raise HTTPException(
                status_code=404,
                detail="Account not found"
            ) 

        return balance

    except HTTPException:
        raise

    except Error:
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )

from app.schemas import MoneyOperation


@router.post("/deposit")
def deposit(operation: MoneyOperation):
    try:
        result = deposit_money(operation)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Account not found or not active"
            )

        return result

    except HTTPException:
        raise

    except Error:
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )

@router.post("/withdraw")
def withdraw(operation: MoneyOperation):
    try:
        result = withdraw_money(operation)

        if result is None:
            raise HTTPException(
                status_code=400,
                detail="Account not found, inactive, or insufficient balance"
            )

        return result

    except HTTPException:
        raise

    except Error:
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )


