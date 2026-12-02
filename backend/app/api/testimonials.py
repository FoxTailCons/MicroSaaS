from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from ..core.db import db as _db
from ..core.auth import get_current_user
from ..core.middleware import check_plan_limit_decorator

router = APIRouter(prefix="/testimonials", tags=["testimonials"])

class Testimonial(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    message: str
    rating: int = Field(ge=1, le=5)
    is_published: bool = True
    created_at: Optional[datetime] = None
    owner_email: str

class TestimonialCreate(BaseModel):
    name: str
    message: str
    rating: int

@router.post("/")
@check_plan_limit_decorator
async def create_testimonial(
    testimonial: TestimonialCreate,
    current_user: dict = Depends(get_current_user),
):
    testimonial_doc = {
        "id": str(uuid.uuid4()),
        "name": testimonial.name,
        "message": testimonial.message,
        "rating": testimonial.rating,
        "is_published": True,
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
    }
    _db.testimonials.insert_one(testimonial_doc)
    return {"id": testimonial_doc["id"], "message": "Depoimento criado com sucesso"}

@router.get("/")
async def list_testimonials(
    current_user: dict = Depends(get_current_user),
):
    testimonials = list(_db.testimonials.find({"owner_email": current_user["email"], "is_published": True}))
    return testimonials