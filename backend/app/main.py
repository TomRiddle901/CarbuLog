from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.routers.auth import router as auth_router
from app.api.routers.rifornimenti import router as rifornimenti_router
from app.api.routers.spese import router as spese_router
from app.api.routers.categorie_spesa import router as categoria_spesa_router
from app.api.routers.veicoli import router as veicoli_router
from app.api.routers.condivisioni import router as condivisioni_router
from app.api.routers.manutenzioni import router as manutenzioni_router
from app.api.routers.promemoria import router as promemoria_router

app = FastAPI(
    title = "CarbuLog API",
    description = "Backend REST API per l'applicazione CarbuLog",
    version = "1.0.0"
)

app.include_router(auth_router)
app.include_router(rifornimenti_router)
app.include_router(spese_router)
app.include_router(categoria_spesa_router)
app.include_router(veicoli_router)
app.include_router(condivisioni_router)
app.include_router(manutenzioni_router)
app.include_router(promemoria_router)

@app.get("/health", tags=["Health"])
async def healt_check():
    return {
        "status": "ok",
        "application": "CarbuLog API"
    }

@app.get("/health/database", tags=["Healt"])
def database_healt(db: Session = Depends(get_db)):
    try:
        result = db.execute(text("SELECT 1;")).scalar_one()

        return {
            "status": "ok",
            "database": "connected",
            "test_query": result
        }
    except Exception as exception:
        raise HTTPException(
            status_code=503,
            detail="Databaase connection failed"
        ) from exception