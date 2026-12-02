from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from ..core.db import db as _db
from ..core.auth import get_current_user
from ..core.middleware import check_plan_limit_decorator

router = APIRouter(prefix="/sheet-cleaner", tags=["sheet_cleaner"])

class SheetRecord(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    file_path: str
    rows_processed: int = 0
    columns_renamed: int = 0
    is_active: bool = True
    created_at: Optional[datetime] = None
    owner_email: str

class SheetRecordCreate(BaseModel):
    filename: str
    file_path: str

@router.post("/")
@check_plan_limit_decorator
async def create_sheet_record(
    sheet: SheetRecordCreate,
    current_user: dict = Depends(get_current_user),
):
    record_doc = {
        "id": str(uuid.uuid4()),
        "filename": sheet.filename,
        "file_path": sheet.file_path,
        "rows_processed": 0,
        "columns_renamed": 0,
        "is_active": True,
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
    }
    _db.sheet_records.insert_one(record_doc)
    return {"id": record_doc["id"], "message": "Registro de planilha criado com sucesso"}

@router.get("/")
async def list_sheet_records(
    current_user: dict = Depends(get_current_user),
):
    records = list(_db.sheet_records.find({"owner_email": current_user["email"]}))
    return records