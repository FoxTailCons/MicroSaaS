from fastapi import Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from jose import JWTError
from .config import PLAN_LIMITS
from .db import db as _db
from typing import Callable, Any, Optional as TypingOptional

async def get_current_user(request: Request):
    authorization = request.headers.get("Authorization")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token de autenticação não fornecido")
    
    token = authorization.split(" ")[1]
    payload = decode_token(token)
    
    if "sub" not in payload:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    user_email = payload.get("sub")
    user = _db.find_one({"email": user_email})
    
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    return user

def check_plan_limit(feature_key: str):
    """FastAPI dependency that checks plan limits.
    Usage: Depends(check_plan_limit("max_bookings"))
    Raises HTTPException 402 if limit exceeded, None if OK.
    """
    async def dependency(request: Request):
        user = await get_current_user(request)
        plan = user.get("plan", "free")
        limits = user.get("limits", {})
        
        # Check if feature is limited and user has exceeded quota
        if feature_key in limits:
            limit_config = limits[feature_key]
            usage = limit_config.get("used", 0)
            quota = limit_config.get("quota", 0)
            
            # -1 means unlimited
            if quota != -1 and usage >= quota:
                raise HTTPException(
                    status_code=402,
                    detail=f"Limite do plano {plan} excedido. Feature: {feature_key}. Upgrade para Pro para mais."
                )
        
        return None
    
    return Depends(dependency)

def check_plan_limit_decorator(func):
    """Decorator to check plan limits for route functions.
    Used as @check_plan_limit_decorator on async route functions.
    The function must accept current_user as a kwarg via Depends(get_current_user).
    Raises HTTPException 402 if limit exceeded.
    """
    import functools
    
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        # Find current_user from kwargs - it's injected by FastAPI Depends
        current_user = kwargs.get("current_user")
        
        if not current_user:
            # If we can't find current_user, just run the function
            return await func(*args, **kwargs)
        
        plan = current_user.get("plan", "free")
        limits = current_user.get("limits", {})
        
        # Check max_bookings limit
        feature_key = "max_bookings"
        if feature_key in limits:
            limit_config = limits[feature_key]
            usage = limit_config.get("used", 0)
            quota = limit_config.get("quota", 0)
            
            # -1 means unlimited
            if quota != -1 and usage >= quota:
                raise HTTPException(
                    status_code=402,
                    detail=f"Limite do plano {plan} excedido. Feature: {feature_key}. Upgrade para Pro para mais."
                )
        
        return await func(*args, **kwargs)
    
    return wrapper