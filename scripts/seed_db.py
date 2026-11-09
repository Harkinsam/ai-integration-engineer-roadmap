#!/usr/bin/env python
"""Seed script to populate the products table with initial data."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from sqlalchemy.ext.asyncio import AsyncSession
from mentorship_lab.config import settings
from mentorship_lab.database import engine, AsyncSessionLocal, Base
from mentorship_lab.models import Product


PRODUCTS = [
    {
        "title": "iPhone 15",
        "category": "Phones",
        "price": 1200,
        "quantity": 15,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "Samsung Galaxy S24",
        "category": "Phones",
        "price": 1100,
        "quantity": 12,
        "rating": 4.7,
        "in_stock": True,
    },
    {
        "title": "Google Pixel 8",
        "category": "Phones",
        "price": 950,
        "quantity": 8,
        "rating": 4.6,
        "in_stock": True,
    },
    {
        "title": "Dell XPS 15",
        "category": "Laptops",
        "price": 1800,
        "quantity": 5,
        "rating": 4.9,
        "in_stock": True,
    },
    {
        "title": "MacBook Air M3",
        "category": "Laptops",
        "price": 1600,
        "quantity": 7,
        "rating": 4.9,
        "in_stock": True,
    },
    {
        "title": "HP Spectre x360",
        "category": "Laptops",
        "price": 1500,
        "quantity": 0,
        "rating": 4.5,
        "in_stock": False,
    },
    {
        "title": "Sony WH-1000XM5",
        "category": "Audio",
        "price": 400,
        "quantity": 20,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "Apple AirPods Pro",
        "category": "Audio",
        "price": 250,
        "quantity": 18,
        "rating": 4.7,
        "in_stock": True,
    },
    {
        "title": "JBL Tune 770NC",
        "category": "Audio",
        "price": 180,
        "quantity": 25,
        "rating": 4.4,
        "in_stock": True,
    },
    {
        "title": "Samsung 55 Inch Smart TV",
        "category": "TV",
        "price": 900,
        "quantity": 6,
        "rating": 4.6,
        "in_stock": True,
    },
    {
        "title": "LG OLED C4",
        "category": "TV",
        "price": 2100,
        "quantity": 0,
        "rating": 4.9,
        "in_stock": False,
    },
    {
        "title": "PlayStation 5",
        "category": "Gaming",
        "price": 600,
        "quantity": 10,
        "rating": 4.9,
        "in_stock": True,
    },
    {
        "title": "Xbox Series X",
        "category": "Gaming",
        "price": 550,
        "quantity": 9,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "Nintendo Switch OLED",
        "category": "Gaming",
        "price": 350,
        "quantity": 14,
        "rating": 4.7,
        "in_stock": True,
    },
    {
        "title": "Logitech MX Master 3S",
        "category": "Accessories",
        "price": 120,
        "quantity": 30,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "Mechanical Gaming Keyboard",
        "category": "Accessories",
        "price": 150,
        "quantity": 22,
        "rating": 4.5,
        "in_stock": True,
    },
    {
        "title": "Samsung Portable SSD",
        "category": "Storage",
        "price": 200,
        "quantity": 17,
        "rating": 4.7,
        "in_stock": True,
    },
    {
        "title": "SanDisk 1TB Flash Drive",
        "category": "Storage",
        "price": 80,
        "quantity": 35,
        "rating": 4.3,
        "in_stock": True,
    },
    {
        "title": "Canon EOS R50",
        "category": "Camera",
        "price": 950,
        "quantity": 4,
        "rating": 4.8,
        "in_stock": True,
    },
    {
        "title": "GoPro Hero 13",
        "category": "Camera",
        "price": 500,
        "quantity": 0,
        "rating": 4.6,
        "in_stock": False,
    },
]


async def seed_products(session: AsyncSession) -> None:
    """Seed the products table."""
    for product_data in PRODUCTS:
        product = Product(**product_data)
        session.add(product)
    await session.commit()
    print(f"Seeded {len(PRODUCTS)} products")


async def main() -> None:
    """Main entry point."""
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed data
    async with AsyncSessionLocal() as session:
        await seed_products(session)

    await engine.dispose()
    print("Database seeding completed!")


if __name__ == "__main__":
    asyncio.run(main())