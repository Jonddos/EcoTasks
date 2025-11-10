from fastapi import APIRouter, HTTPException
from datetime import datetime
from models import RegisterIn, LoginIn, TokenOut, MeOut
from db import users_col
from security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=MeOut, status_code=201)
async def register(data: RegisterIn):
    existing = await users_col.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    doc = {"email": data.email, "password": hash_password(data.password), "created_at": datetime.utcnow().isoformat()}
    res = await users_col.insert_one(doc)
    return MeOut(id=str(res.inserted_id), email=data.email)

@router.post("/login", response_model=TokenOut)
async def login(data: LoginIn):
    user = await users_col.find_one({"email": data.email})
    if not user or not verify_password(data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(str(user["_id"]))
    return TokenOut(access_token=token)