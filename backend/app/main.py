from fastapi import FastAPI

from backend.app.api.v1.auth import router as auth_router
from backend.app.core.exception_handlers import register_exception_handlers

app = FastAPI(title="FastAPI Authentication Example", version="1.0.0")
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth"])

register_exception_handlers(app)

@app.get("/health")
def health_check():
    return {"status": "healthy"}
