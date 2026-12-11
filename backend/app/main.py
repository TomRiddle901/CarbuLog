
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db

app = FastAPI(
    title = "CarbuLog API",
    description = "Backend REST API per l'applicazione CarbuLog.",
    version = "1.0.0"
)

@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "ok",
        "application": "CarbuLog API"
    }

@app.get("/health/database", tags=["Health"])
def database_health(db: Session = Depends(get_db)):
    try:
        result = db.execute(text("SELECT 1")).scalar_one()

        return {
            "status": "ok",
            "database": "connected",
            "test_query": result
        }

    except Exception as exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        ) from exception