from fastapi import APIRouter, Request, Depends, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date
import uuid

from ..core.db import bookings, users, workspaces
from ..core.auth import get_password_hash, verify_password, get_current_user
from ..core.config import PLAN_LIMITS

router = APIRouter(prefix="/bookings", tags=["bookings"])

class Service(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    duration_minutes: int = Field(gt=0)
    price: float = Field(gt=0)
    day_of_week: Optional[str] = None  # "monday", "tuesday", etc.
    is_active: bool = True

class ServiceCreate(BaseModel):
    name: str
    duration_minutes: int
    price: float
    day_of_week: Optional[str] = None

class Booking(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    service_id: str
    client_name: str
    client_whatsapp: str
    date: date
    status: str = "pending"  # pending, confirmed, completed, cancelled
    confirmation_token: Optional[str] = None
    created_at: Optional[datetime] = None

class BookingCreate(BaseModel):
    service_id: str
    client_name: str
    client_whatsapp: str
    date: date

def check_plan_limit_decorator(func):
    """Simple decorator to check plan limits for route functions.
    Must be used after current_user is available via Depends(get_current_user).
    Raises HTTPException 402 if limit exceeded.
    """
    from functools import wraps
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Find current_user from kwargs - it's injected by FastAPI Depends
        current_user = kwargs.get("current_user") or \
            next((arg for arg in args if hasattr(arg, 'get') and arg.get("email", None)), None)
        
        if not current_user:
            # If we can't find current_user, just run the function
            return await func(*args, **kwargs)
        
        plan = current_user.get("plan", "free")
        limits = current_user.get("limits", {})
        
        # Check max_bookings limit
        feature_key = "max_bookings"
        if feature_key in limits:
            limit_config = limits[feature_key]
            usage = limit_config.get("used", 0)
            quota = limit_config.get("quota", 0)
            
            # -1 means unlimited
            if quota != -1 and usage >= quota:
                raise HTTPException(
                    status_code=402,
                    detail=f"Limite do plano {plan} excedido. Feature: {feature_key}. Upgrade para Pro para mais."
                )
        
        return await func(*args, **kwargs)
    return wrapper

@router.post("/services")
@check_plan_limit_decorator
async def create_service(
    service: ServiceCreate,
    current_user: dict = Depends(get_current_user),
):
    # Check plan limit (again, but the decorator already did it)
    plan = current_user.get("plan", "free")
    limits = current_user.get("limits", {})
    
    max_bookings = PLAN_LIMITS.get(plan, PLAN_LIMITS["free"]).get("max_bookings", 3)
    if max_bookings != -1:
        existing = bookings.count_documents({"owner_email": current_user["email"]})
        if existing >= max_bookings:
            raise HTTPException(status_code=402, detail="Limite de serviços excedido no plano free")
    
    # Insert service
    from datetime import datetime as dt
    service_id = str(uuid.uuid4())
    db_insert = {
        "id": service_id,
        "name": service.name,
        "duration_minutes": service.duration_minutes,
        "price": service.price,
        "day_of_week": service.day_of_week,
        "owner_email": current_user["email"],
        "created_at": dt.utcnow(),
        "is_active": True
    }
    
    bookings.insert_one(db_insert)
    
    return {"id": service_id, "message": "Serviço criado com sucesso"}

@router.get("/services")
async def list_services(
    current_user: dict = Depends(get_current_user),
):
    services = list(bookings.find({"owner_email": current_user["email"], "is_active": True}))
    return services

@router.post("/bookings")
@check_plan_limit_decorator
async def create_booking(
    booking: BookingCreate,
    current_user: dict = Depends(get_current_user),
):
    # Check if service exists and belongs to user or is global
    service = bookings.find_one({"id": booking.service_id})
    if not service:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")
    
    # Create booking
    token = str(uuid.uuid4())
    booking_doc = {
        "id": str(uuid.uuid4()),
        "service_id": booking.service_id,
        "client_name": booking.client_name,
        "client_whatsapp": booking.client_whatsapp,
        "date": str(booking.date),
        "status": "pending",
        "confirmation_token": token,
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
    }
    
    bookings.insert_one(booking_doc)
    
    # Generate confirmation URL
    confirmation_url = f"/b/confirm/{token}"
    
    return {
        "booking_id": booking_doc["id"],
        "confirmation_url": confirmation_url,
        "status": "pending"
    }

@router.get("/today")
async def get_today_bookings(
    current_user: dict = Depends(get_current_user),
):
    from datetime import date as date_type
    today = date_type.today().isoformat()
    bookings_today = list(bookings.find({
        "owner_email": current_user["email"],
        "date": today,
        "status": "pending"
    }))
    return bookings_today