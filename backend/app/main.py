from fastapi import FastAPI

app = FastAPI(
    title = "CarbuLog API",
    description = "Backend REST API per l'applicazione CarbuLog",
    version = "1.0.0"
)

@app.get("/healt", tags=["Health"])
async def healt_check():
    return {
        "status": "ok",
        "application": "CarbuLog API"
    }