from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from ..core.db import db as _db
from ..core.auth import get_current_user
from ..core.middleware import check_plan_limit_decorator

router = APIRouter(prefix="/bio-links", tags=["bio_links"])

class BioLink(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    url: str
    sort_order: int = 0
    is_active: bool = True
    created_at: Optional[datetime] = None
    owner_email: str

class BioLinkCreate(BaseModel):
    title: str
    url: str

@router.post("/")
@check_plan_limit_decorator
async def create_bio_link(
    link: BioLinkCreate,
    current_user: dict = Depends(get_current_user),
):
    link_doc = {
        "id": str(uuid.uuid4()),
        "title": link.title,
        "url": link.url,
        "sort_order": link.sort_order,
        "is_active": True,
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
    }
    _db.bio_links.insert_one(link_doc)
    return {"id": link_doc["id"], "message": "Link bio criado com sucesso"}

@router.get("/")
async def list_bio_links(
    current_user: dict = Depends(get_current_user),
):
    links = list(_db.bio_links.find({"owner_email": current_user["email"], "is_active": True}))
    return links