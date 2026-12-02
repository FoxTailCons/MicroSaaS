from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from ..core.db import db as _db
from ..core.auth import get_current_user
from ..core.middleware import check_plan_limit_decorator

router = APIRouter(prefix="/contracts", tags=["contracts"])

class Contract(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: Optional[str] = None
    value: float = Field(gt=0)
    status: str = "draft"  # draft, signed, expired
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    owner_email: str

class ContractCreate(BaseModel):
    title: str
    description: Optional[str] = None
    value: float

@router.post("/")
@check_plan_limit_decorator
async def create_contract(
    contract: ContractCreate,
    current_user: dict = Depends(get_current_user),
):
    contract_doc = {
        "id": str(uuid.uuid4()),
        "title": contract.title,
        "description": contract.description,
        "value": contract.value,
        "status": "draft",
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
    }
    _db.contracts.insert_one(contract_doc)
    return {"id": contract_doc["id"], "message": "Contrato criado com sucesso"}

@router.get("/")
async def list_contracts(
    current_user: dict = Depends(get_current_user),
):
    contracts = list(_db.contracts.find({"owner_email": current_user["email"]}))
    return contracts