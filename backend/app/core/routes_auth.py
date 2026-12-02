from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from jose import JWTError, jwt

from ..core.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from ..core.auth import create_access_token, verify_password, get_password_hash, decode_token
from ..core.db import MongoDB
from pymongo.errors import PyMongoError

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/register")
async def register(
    request: Request,
    db: MongoDB = ...  # Will inject differently
):
    pass