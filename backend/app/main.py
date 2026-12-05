import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.database import engine, Base
from app.config import settings
from app.routes.auth import router as auth_router
from app.routes.repository import router as repository_router
from app.routes.dashboard import router as dashboard_router
from app.routes.documentation import router as documentation_router

# Initialize database tables on application startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CodeCompass AI - Backend Intelligence API",
    description="AI-powered repository analysis and metadata extraction.",
    version="1.0.0"
)

# CORS configuration to support React Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include module routers
app.include_router(auth_router)
app.include_router(repository_router)
app.include_router(dashboard_router)
app.include_router(documentation_router)

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "CodeCompass AI Backend Engine",
        "version": "1.0.0",
        "docs_url": "/docs"
    }

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"An internal server error occurred: {str(exc)}"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
