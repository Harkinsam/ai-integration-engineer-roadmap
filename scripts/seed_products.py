#!/usr/bin/env python
"""Seed script to populate the products table with initial data."""

import asyncio
from decimal import Decimal

from mentorship_lab.database import engine, init_db, close_db
from mentorship_lab.models import Product
from mentorship_lab.repositories.product_repo import ProductRepository
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# 20 products from the original catalog.py
PRODUCTS_DATA = [
    {
        "title": "iPhone 15",
        "category": "Phones",
        "price_cents": 120000,
        "quantity": 15,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "Samsung Galaxy S24",
        "category": "Phones",
        "price_cents": 110000,
        "quantity": 12,
        "rating": 4.7,
        "in_stock": True,
    },
    {
        "title": "Google Pixel 8",
        "category": "Phones",
        "price_cents": 95000,
        "quantity": 8,
        "rating": 4.6,
        "in_stock": True,
    },
    {
        "title": "Dell XPS 15",
        "category": "Laptops",
        "price_cents": 180000,
        "quantity": 5,
        "rating": 4.9,
        "in_stock": True,
    },
    {
        "title": "MacBook Air M3",
        "category": "Laptops",
        "price_cents": 160000,
        "quantity": 7,
        "rating": 4.9,
        "in_stock": True,
    },
    {
        "title": "HP Spectre x360",
        "category": "Laptops",
        "price_cents": 150000,
        "quantity": 0,
        "rating": 4.5,
        "in_stock": False,
    },
    {
        "title": "Sony WH-1000XM5",
        "category": "Audio",
        "price_cents": 40000,
        "quantity": 20,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "Apple AirPods Pro",
        "category": "Audio",
        "price_cents": 25000,
        "quantity": 18,
        "rating": 4.7,
        "in_stock": True,
    },
    {
        "title": "JBL Tune 770NC",
        "category": "Audio",
        "price_cents": 18000,
        "quantity": 25,
        "rating": 4.4,
        "in_stock": True,
    },
    {
        "title": "Samsung 55 Inch Smart TV",
        "category": "TV",
        "price_cents": 90000,
        "quantity": 6,
        "rating": 4.6,
        "in_stock": True,
    },
    {
        "title": "LG OLED C4",
        "category": "TV",
        "price_cents": 210000,
        "quantity": 0,
        "rating": 4.9,
        "in_stock": False,
    },
    {
        "title": "PlayStation 5",
        "category": "Gaming",
        "price_cents": 60000,
        "quantity": 10,
        "rating": 4.9,
        "in_stock": True,
    },
    {
        "title": "Xbox Series X",
        "category": "Gaming",
        "price_cents": 55000,
        "quantity": 9,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "Nintendo Switch OLED",
        "category": "Gaming",
        "price_cents": 35000,
        "quantity": 14,
        "rating": 4.7,
        "in_stock": True,
    },
    {
        "title": "Logitech MX Master 3S",
        "category": "Accessories",
        "price_cents": 12000,
        "quantity": 30,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "Mechanical Gaming Keyboard",
        "category": "Accessories",
        "price_cents": 15000,
        "quantity": 22,
        "rating": 4.5,
        "in_stock": True,
    },
    {
        "title": "Samsung Portable SSD",
        "category": "Storage",
        "price_cents": 20000,
        "quantity": 17,
        "rating": 4.7,
        "in_stock": True,
    },
    {
        "title": "SanDisk 1TB Flash Drive",
        "category": "Storage",
        "price_cents": 8000,
        "quantity": 35,
        "rating": 4.3,
        "in_stock": True,
    },
    {
        "title": "Canon EOS R50",
        "category": "Camera",
        "price_cents": 95000,
        "quantity": 4,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "GoPro Hero 13",
        "category": "Camera",
        "price_cents": 50000,
        "quantity": 0,
        "rating": 4.6,
        "in_stock": False,
    },
]


async def seed_products() -> None:
    await init_db()

    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        repo = ProductRepository(session)

        # Check if products already exist
        existing_count = await repo.count_all()
        if existing_count > 0:
            print(f"Database already has {existing_count} products. Skipping seed.")
            return

        print("Seeding products...")
        for product_data in PRODUCTS_DATA:
            product = Product(**product_data)
            await repo.create(product)

        await session.commit()
        print(f"Seeded {len(PRODUCTS_DATA)} products successfully!")

    await close_db()


if __name__ == "__main__":
    asyncio.run(seed_products())