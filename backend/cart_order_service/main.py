import os
import httpx
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from bson import ObjectId
from typing import List

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.database import get_database, close_connection
from shared.auth import get_current_user

app = FastAPI(title="SnapShop Cart & Order Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = os.getenv("DB_NAME", "snapshop_cart_orders")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://product-service:8002")
DELIVERY_SERVICE_URL = os.getenv("DELIVERY_SERVICE_URL", "http://delivery-service:8004")

db = get_database(DB_NAME)
carts_collection = db["carts"]
orders_collection = db["orders"]


# ── Models ──────────────────────────────────────────────

class CartAddRequest(BaseModel):
    product_id: str
    quantity: int = 1


class CartRemoveRequest(BaseModel):
    product_id: str


# ── Helpers ─────────────────────────────────────────────

async def fetch_product(product_id: str) -> dict:
    """Fetch product details from the Product Catalog Service."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{PRODUCT_SERVICE_URL}/products/{product_id}", timeout=5.0)
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        pass
    return None


def serialize_order(order: dict) -> dict:
    return {
        "id": str(order["_id"]),
        "user_id": order["user_id"],
        "items": order["items"],
        "total": order["total"],
        "reference_id": order["reference_id"],
        "created_at": order["created_at"],
    }


# ── Cart Routes ─────────────────────────────────────────

@app.post("/cart/add")
async def add_to_cart(req: CartAddRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]

    # Verify product exists
    product = await fetch_product(req.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Find or create cart
    cart = await carts_collection.find_one({"user_id": user_id})

    if cart:
        # Check if product already in cart
        items = cart.get("items", [])
        found = False
        for item in items:
            if item["product_id"] == req.product_id:
                item["quantity"] += req.quantity
                found = True
                break
        if not found:
            items.append({
                "product_id": req.product_id,
                "name": product.get("name", ""),
                "price": product.get("price", 0),
                "image_url": product.get("image_url", ""),
                "quantity": req.quantity,
            })
        await carts_collection.update_one(
            {"user_id": user_id},
            {"$set": {"items": items, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
    else:
        await carts_collection.insert_one({
            "user_id": user_id,
            "items": [{
                "product_id": req.product_id,
                "name": product.get("name", ""),
                "price": product.get("price", 0),
                "image_url": product.get("image_url", ""),
                "quantity": req.quantity,
            }],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })

    return {"message": "Item added to cart"}


@app.post("/cart/remove")
async def remove_from_cart(req: CartRemoveRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    cart = await carts_collection.find_one({"user_id": user_id})

    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")

    items = [i for i in cart.get("items", []) if i["product_id"] != req.product_id]
    await carts_collection.update_one(
        {"user_id": user_id},
        {"$set": {"items": items, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    return {"message": "Item removed from cart"}


@app.get("/cart")
async def get_cart(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    cart = await carts_collection.find_one({"user_id": user_id})

    if not cart or not cart.get("items"):
        return {"items": [], "total": 0}

    items = cart.get("items", [])
    total = sum(item["price"] * item["quantity"] for item in items)
    return {"items": items, "total": round(total, 2)}


# ── Order Routes ────────────────────────────────────────

@app.post("/order/create", status_code=status.HTTP_201_CREATED)
async def create_order(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    cart = await carts_collection.find_one({"user_id": user_id})

    if not cart or not cart.get("items"):
        raise HTTPException(status_code=400, detail="Cart is empty")

    items = cart["items"]
    total = sum(item["price"] * item["quantity"] for item in items)

    import uuid
    reference_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"

    order_doc = {
        "user_id": user_id,
        "items": items,
        "total": round(total, 2),
        "reference_id": reference_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = await orders_collection.insert_one(order_doc)
    order_id = str(result.inserted_id)

    # Notify Delivery Service to create delivery tracking
    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                f"{DELIVERY_SERVICE_URL}/delivery/create",
                json={"order_id": order_id, "reference_id": reference_id},
                timeout=5.0,
            )
    except Exception:
        pass  # Delivery tracking can be created later

    # Clear cart after order
    await carts_collection.update_one(
        {"user_id": user_id},
        {"$set": {"items": [], "updated_at": datetime.now(timezone.utc).isoformat()}}
    )

    return {
        "message": "Order placed successfully",
        "order_id": order_id,
        "reference_id": reference_id,
        "total": round(total, 2),
    }


@app.get("/orders")
async def list_orders(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    cursor = orders_collection.find({"user_id": user_id}).sort("created_at", -1)
    orders = await cursor.to_list(length=50)
    return {"orders": [serialize_order(o) for o in orders]}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "cart-order-service"}


@app.on_event("shutdown")
async def shutdown():
    await close_connection()
