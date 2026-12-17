
from fastapi import APIRouter, HTTPException
from psycopg import Error

from app.schemas import UserCreate
from app.services.user_service import create_user


router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.post("/")
def create_new_user(user: UserCreate):
    try:
        return create_user(user)

    except Error as error:
        if error.sqlstate == "23505":
            raise HTTPException(
                status_code=409,
                detail="Email or phone number already exists"
            )

        raise HTTPException(
            status_code=500,
            detail="Database error"
        )
