from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from passlib.context import CryptContext
from jose import JWTError, jwt

from ..core.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from ..core.auth import create_access_token, verify_password, get_password_hash, authenticate_user, decode_token, get_current_user
from ..core.db import db as mongo_db

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/register")
async def register(request: Request):
    form = await request.form()
    email = form.get("email")
    password = form.get("password")
    name = form.get("name", "")
    
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email e senha são obrigatórios")
    
    # Check if user already exists
    existing = mongo_db.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="Email já está em uso")
    
    # Create user
    hashed_password = get_password_hash(password)
    workspace_slug = email.split("@")[0].replace(".", "-")
    
    mongo_db.insert_one({
        "email": email,
        "hashed_password": hashed_password,
        "name": name,
        "plan": "free",
        "limits": {
            "max_bookings": {"used": 0, "quota": 3},
            "max_proposals": {"used": 0, "quota": 3},
            "max_urls_monitor": {"used": 0, "quota": 3},
            "max_testimonials": {"used": 0, "quota": 5},
            "max_contracts": {"used": 0, "quota": 1},
        },
        "workspace_slug": workspace_slug,
        "created_at": datetime.utcnow(),
    })
    
    # Create workspace
    mongo_db.workspaces.insert_one({
        "slug": workspace_slug,
        "owner_email": email,
        "plan": "free",
        "brand_color": "#3B82F6",
        "logo_url": "",
        "created_at": datetime.utcnow(),
    })
    
    # Create user profile linked to workspace
    user_id = mongo_db.find_one({"email": email})["_id"]
    mongo_db.users.update_one(
        {"_id": user_id},
        {"$set": {"workspace_id": workspace_slug, "plan": "free"}}
    )
    
    # Create access token
    access_token = create_access_token(data={"sub": email})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "email": email,
            "plan": "free",
            "workspace_id": workspace_slug,
        }
    }

@router.post("/login")
async def login(request: Request):
    form = await request.form()
    email = form.get("email")
    password = form.get("password")
    
    user = authenticate_user(mongo_db, email, password)
    
    if not user:
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    
    access_token = create_access_token(data={"sub": user["email"]})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "email": user["email"],
            "plan": user.get("plan", "free"),
            "workspace_id": user.get("workspace_id"),
        }
    }

@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return {
        "email": current_user["email"],
        "plan": current_user.get("plan", "free"),
        "workspace_id": current_user.get("workspace_id"),
    }