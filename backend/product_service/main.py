import os
import json
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from bson import ObjectId

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.database import get_database, close_connection

app = FastAPI(title="SnapShop Product Catalog Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = os.getenv("DB_NAME", "snapshop_products")
db = get_database(DB_NAME)
products_collection = db["products"]


# ── Seed Data ───────────────────────────────────────────

SEED_PRODUCTS = [
    # Fruits & Vegetables
    {"name": "Fresh Bananas", "description": "A bunch of ripe yellow bananas, rich in potassium.", "price": 40.0, "category": "Fruits & Vegetables", "image_url": "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?w=400", "available": True},
    {"name": "Red Apples", "description": "Crisp and sweet red apples, perfect for snacking.", "price": 120.0, "category": "Fruits & Vegetables", "image_url": "https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?w=400", "available": True},
    {"name": "Organic Tomatoes", "description": "Farm-fresh organic tomatoes for salads and cooking.", "price": 35.0, "category": "Fruits & Vegetables", "image_url": "https://images.unsplash.com/photo-1546470427-0d4db154ceb8?w=400", "available": True},
    {"name": "Baby Spinach", "description": "Tender baby spinach leaves, great for smoothies.", "price": 60.0, "category": "Fruits & Vegetables", "image_url": "https://images.unsplash.com/photo-1576045057995-568f588f82fb?w=400", "available": True},

    # Dairy & Breakfast
    {"name": "Full Cream Milk 1L", "description": "Fresh full cream milk delivered daily.", "price": 65.0, "category": "Dairy & Breakfast", "image_url": "https://images.unsplash.com/photo-1563636619-e9143da7973b?w=400", "available": True},
    {"name": "Greek Yogurt", "description": "Thick and creamy Greek yogurt, high in protein.", "price": 90.0, "category": "Dairy & Breakfast", "image_url": "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=400", "available": True},
    {"name": "Brown Eggs (12 pack)", "description": "Farm-fresh brown eggs, free-range.", "price": 85.0, "category": "Dairy & Breakfast", "image_url": "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?w=400", "available": True},
    {"name": "Multigrain Bread", "description": "Freshly baked multigrain bread loaf.", "price": 55.0, "category": "Dairy & Breakfast", "image_url": "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=400", "available": True},

    # Snacks & Beverages
    {"name": "Classic Potato Chips", "description": "Crunchy salted potato chips, party size.", "price": 50.0, "category": "Snacks & Beverages", "image_url": "https://images.unsplash.com/photo-1566478989037-eec170784d0b?w=400", "available": True},
    {"name": "Dark Chocolate Bar", "description": "70% cocoa dark chocolate for the true connoisseur.", "price": 150.0, "category": "Snacks & Beverages", "image_url": "https://images.unsplash.com/photo-1481391319762-47dff72954d9?w=400", "available": True},
    {"name": "Cold Brew Coffee", "description": "Ready-to-drink cold brew coffee, 250ml.", "price": 120.0, "category": "Snacks & Beverages", "image_url": "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?w=400", "available": True},
    {"name": "Sparkling Water 1L", "description": "Naturally carbonated mineral water.", "price": 45.0, "category": "Snacks & Beverages", "image_url": "https://images.unsplash.com/photo-1523362628745-0c100150b504?w=400", "available": True},

    # Household Essentials
    {"name": "Dish Washing Liquid", "description": "Lemon-scented dish washing liquid, 500ml.", "price": 99.0, "category": "Household Essentials", "image_url": "https://images.unsplash.com/photo-1585751119414-ef2636f8aede?w=400", "available": True},
    {"name": "Toilet Paper (6 rolls)", "description": "Soft 3-ply toilet paper, pack of 6.", "price": 180.0, "category": "Household Essentials", "image_url": "https://images.unsplash.com/photo-1584556812952-905ffd0c611a?w=400", "available": True},
    {"name": "All-Purpose Cleaner", "description": "Surface cleaner spray for kitchen and bathroom.", "price": 130.0, "category": "Household Essentials", "image_url": "https://images.unsplash.com/photo-1563453392212-326f5e854473?w=400", "available": True},
    {"name": "Garbage Bags (30 pcs)", "description": "Heavy duty black garbage bags.", "price": 75.0, "category": "Household Essentials", "image_url": "https://images.unsplash.com/photo-1610557892470-55d9e80c0bce?w=400", "available": True},

    # Personal Care
    {"name": "Herbal Shampoo", "description": "Gentle herbal shampoo for all hair types, 300ml.", "price": 220.0, "category": "Personal Care", "image_url": "https://images.unsplash.com/photo-1535585209827-a15fcdbc4c2d?w=400", "available": True},
    {"name": "Hand Sanitizer 500ml", "description": "Alcohol-based hand sanitizer with aloe vera.", "price": 149.0, "category": "Personal Care", "image_url": "https://images.unsplash.com/photo-1584483766114-2cea6facdf57?w=400", "available": True},
    {"name": "Bamboo Toothbrush Set", "description": "Eco-friendly bamboo toothbrush, set of 4.", "price": 199.0, "category": "Personal Care", "image_url": "https://images.unsplash.com/photo-1607613009820-a29f7bb81c04?w=400", "available": True},
    {"name": "Moisturizing Face Cream", "description": "Daily moisturizer with SPF 30 protection.", "price": 350.0, "category": "Personal Care", "image_url": "https://images.unsplash.com/photo-1556228578-0d85b1a4d571?w=400", "available": True},
]


@app.on_event("startup")
async def seed_data():
    count = await products_collection.count_documents({})
    if count == 0:
        for product in SEED_PRODUCTS:
            product["created_at"] = datetime.now(timezone.utc).isoformat()
        await products_collection.insert_many(SEED_PRODUCTS)
        print(f"Seeded {len(SEED_PRODUCTS)} products into the database.")


# ── Helper ──────────────────────────────────────────────

def serialize_product(product: dict) -> dict:
    return {
        "id": str(product["_id"]),
        "name": product["name"],
        "description": product["description"],
        "price": product["price"],
        "category": product["category"],
        "image_url": product["image_url"],
        "available": product["available"],
    }


# ── Routes ──────────────────────────────────────────────

@app.get("/products")
async def list_products(category: str = None, skip: int = 0, limit: int = 50):
    query = {}
    if category:
        query["category"] = category
    cursor = products_collection.find(query).skip(skip).limit(limit)
    products = await cursor.to_list(length=limit)
    return {"products": [serialize_product(p) for p in products]}


@app.get("/products/{product_id}")
async def get_product(product_id: str):
    try:
        product = await products_collection.find_one({"_id": ObjectId(product_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid product ID format")

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return serialize_product(product)


@app.get("/categories")
async def list_categories():
    categories = await products_collection.distinct("category")
    return {"categories": categories}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "product-service"}


@app.on_event("shutdown")
async def shutdown():
    await close_connection()
