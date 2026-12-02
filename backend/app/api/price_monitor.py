from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from ..core.db import db as _db
from ..core.auth import get_current_user
from ..core.middleware import check_plan_limit_decorator

router = APIRouter(prefix="/price-monitor", tags=["price_monitor"])

class PriceAlert(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    product_name: str
    target_price: float = Field(gt=0)
    current_price: float = Field(ge=0)
    alert_threshold: float = Field(gt=0, default=10.0)
    is_active: bool = True
    created_at: Optional[datetime] = None
    owner_email: str

class PriceAlertCreate(BaseModel):
    product_name: str
    target_price: float

@router.post("/")
@check_plan_limit_decorator
async def create_price_alert(
    alert: PriceAlertCreate,
    current_user: dict = Depends(get_current_user),
):
    alert_doc = {
        "id": str(uuid.uuid4()),
        "product_name": alert.product_name,
        "target_price": alert.target_price,
        "current_price": alert.target_price,
        "alert_threshold": alert.alert_threshold,
        "is_active": True,
        "owner_email": current_user["email"],
        "created_at": datetime.utcnow(),
    }
    _db.price_alerts.insert_one(alert_doc)
    return {"id": alert_doc["id"], "message": "Alerta de preço criado com sucesso"}

@router.get("/")
async def list_price_alerts(
    current_user: dict = Depends(get_current_user),
):
    alerts = list(_db.price_alerts.find({"owner_email": current_user["email"], "is_active": True}))
    return alerts