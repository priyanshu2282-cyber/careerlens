from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.resume import router as resume_router
from app.core.config import settings
from app.api.auth import router as auth_router
from app.api.jobs import router as jobs_router
from app.api.chat import router as chat_router

app = FastAPI(
    title="CareerLens",
    description="Agentic AI Career Intelligence Platform",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(jobs_router)
app.include_router(chat_router)

@app.get("/")
def root():
    return {
        "message": "Welcome to CareerLens"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": "CareerLens"
    }