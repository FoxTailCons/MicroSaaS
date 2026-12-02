from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from ..core.db import db as _db
from ..core.auth import get_current_user
from ..core.middleware import check_plan_limit_decorator

router = APIRouter(prefix="/proposals", tags=["proposals"])

class Proposal(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: Optional[str] = None
    value: float = Field(gt=0)
    status: str = "pending"  # pending, approved, rejected
    created_at: Optional[datetime] = None
    owner_email: str

class ProposalCreate(BaseModel):
    title: str
    description: Optional[str] = None
    value: float

@router.post("/")
@check_plan_limit_decorator
async def create_proposal(
    proposal: ProposalCreate,
    current_user: dict = Depends(get_current_user),
):
    proposal_doc = {
        "id": str(uuid.uuid4()),
        "title": proposal.title,
        "description": proposal.description,
        "value": proposal.value,
        "status": "pending",
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
    }
    _db.proposals.insert_one(proposal_doc)
    return {"id": proposal_doc["id"], "message": "Proposta criada com sucesso"}

@router.get("/")
async def list_proposals(
    current_user: dict = Depends(get_current_user),
):
    proposals = list(_db.proposals.find({"owner_email": current_user["email"]}))
    return proposals