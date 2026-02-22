from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from bson import ObjectId

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.database import get_database, close_connection
from shared.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    HARDCODED_OTP,
)

app = FastAPI(title="SnapShop User Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = os.getenv("DB_NAME", "snapshop_users")
db = get_database(DB_NAME)
users_collection = db["users"]


# ── Models ──────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    otp: str = "1234"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    created_at: str


# ── Routes ──────────────────────────────────────────────

@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register(req: RegisterRequest):
    # Verify hardcoded OTP
    if req.otp != HARDCODED_OTP:
        raise HTTPException(status_code=400, detail="Invalid OTP. Use 1234.")

    # Check if user already exists
    existing = await users_collection.find_one({"email": req.email})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user_doc = {
        "name": req.name,
        "email": req.email,
        "password": hash_password(req.password),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = await users_collection.insert_one(user_doc)

    return {
        "message": "User registered successfully",
        "user_id": str(result.inserted_id),
    }


@app.post("/login")
async def login(req: LoginRequest):
    user = await users_collection.find_one({"email": req.email})
    if not user or not verify_password(req.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(
        data={"sub": str(user["_id"]), "email": user["email"]}
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": str(user["_id"]),
        "name": user["name"],
    }


@app.get("/profile", response_model=UserResponse)
async def get_profile(current_user: dict = Depends(get_current_user)):
    user = await users_collection.find_one({"_id": ObjectId(current_user["user_id"])})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserResponse(
        id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
        created_at=user["created_at"],
    )


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "user-service"}


@app.on_event("shutdown")
async def shutdown():
    await close_connection()
