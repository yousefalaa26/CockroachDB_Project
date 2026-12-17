from fastapi import APIRouter, HTTPException
from psycopg import Error

from app.schemas import TransferRequest
from app.services.transfer_service import (
    transfer_money,
    get_account_transactions
)


router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"]
)


@router.post("/transfer")
def create_transfer(transfer: TransferRequest):
    try:
        return transfer_money(transfer)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Error as error:
        if error.sqlstate == "23503":
            raise HTTPException(
                status_code=404,
                detail="Account or user not found"
            )

        if error.sqlstate == "23505":
            raise HTTPException(
                status_code=409,
                detail="Duplicate transaction request"
            )

        raise HTTPException(
            status_code=500,
            detail="Database error"
        )
@router.get("/{account_id}")
def read_account_transactions(account_id: str):
    try:
        return get_account_transactions(account_id)

    except Error:
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )