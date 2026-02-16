from fastapi import FastAPI
from .routers import media

app = FastAPI(title="Media Gallery API")

@app.get("/health")
def health_check():
    return {"status": "ok"}

app.include_router(media.router)
