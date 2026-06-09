from fastapi import FastAPI
from app.api.v1 import api_router

app = FastAPI(
    title="PKOS RAG System API",
    description="Backend API for Personal Knowledge OS RAG System",
    version="0.1.0",
)

app.include_router(api_router, prefix="/api/v1")

@app.get("/")
def root():
    return {"message": "Welcome to PKOS API"}
