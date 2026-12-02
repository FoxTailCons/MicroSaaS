from fastapi import APIRouter, Request, Depends, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date
import uuid

from ..core.db import bookings, users, workspaces
from ..core.auth import get_password_hash, verify_password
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

@router.post("/services")
@check_plan_limit("max_bookings")
async def create_service(
    service: ServiceCreate,
    current_user: dict = Depends(get_current_user),
    db: ... = ...,
):
    # Check plan limit
    plan = current_user.get("plan", "free")
    limits = current_user.get("limits", {})
    
    max_bookings = PLAN_LIMITS.get(plan, PLAN_LIMITS["free"]).get("max_bookings", 3)
    if max_bookings != -1:
        user_services_count = bookings.count_documents({"owner_email": current_user["email"], "day_of_week": service.day_of_week}) if service.day_of_week else 0
        # This is simplified - in reality we'd track per-service
        existing = bookings.count_documents({"owner_email": current_user["email"]})
        if existing >= max_bookings:
            raise HTTPException(status_code=402, detail="Limite de serviços excedido no plano free")
    
    db.insert_one({
        "id": service.id,
        "name": service.name,
        "duration_minutes": service.duration_minutes,
        "price": service.price,
        "day_of_week": service.day_of_week,
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
        "is_active": True
    })
    
    return {"id": service.id, "message": "Serviço criado com sucesso"}

@router.get("/services")
async def list_services(
    current_user: dict = Depends(get_current_user),
    db: ... = ...,
):
    services = list(bookings.find({"owner_email": current_user["email"], "is_active": True}))
    return services

@router.post("/bookings")
@check_plan_limit("max_bookings")
async def create_booking(
    booking: BookingCreate,
    current_user: dict = Depends(get_current_user),
    db: ... = ...,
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
    db: ... = ...,
):
    from datetime import date as date_type
    today = date_type.today().isoformat()
    bookings_today = list(bookings.find({
        "owner_email": current_user["email"],
        "date": today,
        "status": "pending"
    }))
    return bookings_today