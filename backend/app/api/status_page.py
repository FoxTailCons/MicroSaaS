from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from ..core.db import db as _db
from ..core.auth import get_current_user
from ..core.middleware import check_plan_limit_decorator

router = APIRouter(prefix="/status-page", tags=["status_page"])

class StatusPage(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: Optional[str] = None
    is_published: bool = False
    settings: dict = {}
    created_at: Optional[datetime] = None
    owner_email: str

class StatusPageCreate(BaseModel):
    name: str
    description: Optional[str] = None

@router.post("/")
@check_plan_limit_decorator
async def create_status_page(
    page: StatusPageCreate,
    current_user: dict = Depends(get_current_user),
):
    page_doc = {
        "id": str(uuid.uuid4()),
        "name": page.name,
        "description": page.description,
        "is_published": False,
        "settings": {},
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
    }
    _db.status_pages.insert_one(page_doc)
    return {"id": page_doc["id"], "message": "Página de status criada com sucesso"}

@router.get("/")
async def list_status_pages(
    current_user: dict = Depends(get_current_user),
):
    pages = list(_db.status_pages.find({"owner_email": current_user["email"]}))
    return pages