from fastapi import FastAPI, Request, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware
from pymongo import MongoClient

from .core.config import MONGODB_URI, MONGODB_DATABASE, SECRET_KEY, FRONTEND_URL
from .core.db import client, db
from .core.auth import create_access_token, decode_token, get_user_email_from_token, get_current_user
from .core.middleware import check_plan_limit

from .api.auth import router as auth_router
from .api.bookings import router as bookings_router
from .api.proposals import router as proposals_router
from .api.price_monitor import router as price_monitor_router
from .api.bio_links import router as bio_links_router
from .api.testimonials import router as testimonials_router
from .api.sheet_cleaner import router as sheet_cleaner_router
from .api.status_page import router as status_page_router
from .api.contracts import router as contracts_router

app = FastAPI(
    title="Micro-SaaS Hub API",
    description="Plataforma modular de Micro-SaaS com autenticação única e planos centralizados",
    version="1.0.0",
)

# Database connection
client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
database = client[MONGODB_DATABASE]
mongo_db = database

# Dependency to get DB
def get_db():
    try:
        yield mongo_db
    finally:
        pass

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Session middleware for auth
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
)

# Health check
@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "micro-saas-api"}

# Authentication routes
app.include_router(auth_router, prefix="/api/auth", tags=["auth"])

# Protected routes
@app.get("/api/me")
async def me(current_user: dict = Depends(get_current_user)):
    return {
        "email": current_user["email"],
        "plan": current_user.get("plan", "free"),
        "workspace_id": current_user.get("workspace_id"),
    }

# Include module routers with plan limit checks
app.include_router(bookings_router, prefix="/api/bookings", tags=["bookings"])
app.include_router(proposals_router, prefix="/api/proposals", tags=["proposals"])
app.include_router(price_monitor_router, prefix="/api/price-monitor", tags=["price_monitor"])
app.include_router(bio_links_router, prefix="/api/bio-links", tags=["bio_links"])
app.include_router(testimonials_router, prefix="/api/testimonials", tags=["testimonials"])
app.include_router(sheet_cleaner_router, prefix="/api/sheet-cleaner", tags=["sheet_cleaner"])
app.include_router(status_page_router, prefix="/api/status-page", tags=["status_page"])
app.include_router(contracts_router, prefix="/api/contracts", tags=["contracts"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)