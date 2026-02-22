import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from bson import ObjectId
from typing import Optional

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.database import get_database, close_connection
from shared.auth import get_current_user

app = FastAPI(title="SnapShop Delivery & Order Status Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = os.getenv("DB_NAME", "snapshop_delivery")
db = get_database(DB_NAME)
deliveries_collection = db["deliveries"]

STATUS_FLOW = ["PLACED", "PACKED", "OUT_FOR_DELIVERY", "DELIVERED"]


# ── Models ──────────────────────────────────────────────

class DeliveryCreateRequest(BaseModel):
    order_id: str
    reference_id: str


class StatusUpdateRequest(BaseModel):
    status: str


# ── Routes ──────────────────────────────────────────────

@app.post("/delivery/create")
async def create_delivery(req: DeliveryCreateRequest):
    """Internal endpoint called by Cart & Order Service when an order is placed."""
    existing = await deliveries_collection.find_one({"order_id": req.order_id})
    if existing:
        return {"message": "Delivery tracking already exists"}

    delivery_doc = {
        "order_id": req.order_id,
        "reference_id": req.reference_id,
        "status": "PLACED",
        "status_history": [
            {"status": "PLACED", "timestamp": datetime.now(timezone.utc).isoformat()}
        ],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await deliveries_collection.insert_one(delivery_doc)
    return {"message": "Delivery tracking created", "status": "PLACED"}


@app.get("/order/{order_id}/status")
async def get_order_status(order_id: str, current_user: dict = Depends(get_current_user)):
    delivery = await deliveries_collection.find_one({"order_id": order_id})
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery record not found")

    return {
        "order_id": delivery["order_id"],
        "reference_id": delivery.get("reference_id", ""),
        "status": delivery["status"],
        "status_history": delivery.get("status_history", []),
        "updated_at": delivery["updated_at"],
    }


@app.post("/order/{order_id}/update-status")
async def update_order_status(order_id: str, req: StatusUpdateRequest):
    """Update the delivery status. No auth required (internal/manual trigger)."""
    if req.status not in STATUS_FLOW:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {STATUS_FLOW}",
        )

    delivery = await deliveries_collection.find_one({"order_id": order_id})
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery record not found")

    current_idx = STATUS_FLOW.index(delivery["status"])
    new_idx = STATUS_FLOW.index(req.status)

    if new_idx <= current_idx:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot move from {delivery['status']} to {req.status}. Status can only advance forward.",
        )

    history = delivery.get("status_history", [])
    history.append({
        "status": req.status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    await deliveries_collection.update_one(
        {"order_id": order_id},
        {"$set": {
            "status": req.status,
            "status_history": history,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }}
    )

    return {"message": f"Status updated to {req.status}", "status": req.status}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "delivery-service"}


@app.on_event("shutdown")
async def shutdown():
    await close_connection()
