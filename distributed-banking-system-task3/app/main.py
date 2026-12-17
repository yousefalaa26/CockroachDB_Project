
from fastapi import FastAPI
from app.database import check_database_connection
from app.routes.accounts import router as accounts_router
from app.routes.transactions import router as transactions_router
from app.routes.users import router as users_router

app = FastAPI(
    title="Distributed Banking System API",
    description="Banking API powered by CockroachDB",
    version="1.0.0"
)

# Register API routes
app.include_router(accounts_router)
app.include_router(transactions_router)
app.include_router(users_router)

@app.get("/")
def home():
    return {
        "message": "Distributed Banking System API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/health/db")
def database_health():
    try:
        accounts_count = check_database_connection()
        return {
            "status": "connected",
            "database": "CockroachDB",
            "accounts_count": accounts_count
        }
    except Exception as error:
        return {
            "status": "error",
            "message": str(error)
        }
