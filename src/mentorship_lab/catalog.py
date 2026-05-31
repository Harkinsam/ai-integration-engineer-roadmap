products = [
    {
        "id": 1,
        "title": "iPhone 15",
        "category": "Phones",
        "price": 1200,
        "quantity": 15,
        "rating": 4.8,
        "in_stock": True
    },
    {
        "id": 2,
        "title": "Samsung Galaxy S24",
        "category": "Phones",
        "price": 1100,
        "quantity": 12,
        "rating": 4.7,
        "in_stock": True
    },
    {
        "id": 3,
        "title": "Google Pixel 8",
        "category": "Phones",
        "price": 950,
        "quantity": 8,
        "rating": 4.6,
        "in_stock": True
    },
    {
        "id": 4,
        "title": "Dell XPS 15",
        "category": "Laptops",
        "price": 1800,
        "quantity": 5,
        "rating": 4.9,
        "in_stock": True
    },
    {
        "id": 5,
        "title": "MacBook Air M3",
        "category": "Laptops",
        "price": 1600,
        "quantity": 7,
        "rating": 4.9,
        "in_stock": True
    },
    {
        "id": 6,
        "title": "HP Spectre x360",
        "category": "Laptops",
        "price": 1500,
        "quantity": 0,
        "rating": 4.5,
        "in_stock": False
    },
    {
        "id": 7,
        "title": "Sony WH-1000XM5",
        "category": "Audio",
        "price": 400,
        "quantity": 20,
        "rating": 4.8,
        "in_stock": True
    },
    {
        "id": 8,
        "title": "Apple AirPods Pro",
        "category": "Audio",
        "price": 250,
        "quantity": 18,
        "rating": 4.7,
        "in_stock": True
    },
    {
        "id": 9,
        "title": "JBL Tune 770NC",
        "category": "Audio",
        "price": 180,
        "quantity": 25,
        "rating": 4.4,
        "in_stock": True
    },
    {
        "id": 10,
        "title": "Samsung 55 Inch Smart TV",
        "category": "TV",
        "price": 900,
        "quantity": 6,
        "rating": 4.6,
        "in_stock": True
    },
    {
        "id": 11,
        "title": "LG OLED C4",
        "category": "TV",
        "price": 2100,
        "quantity": 0,
        "rating": 4.9,
        "in_stock": False
    },
    {
        "id": 12,
        "title": "PlayStation 5",
        "category": "Gaming",
        "price": 600,
        "quantity": 10,
        "rating": 4.9,
        "in_stock": True
    },
    {
        "id": 13,
        "title": "Xbox Series X",
        "category": "Gaming",
        "price": 550,
        "quantity": 9,
        "rating": 4.8,
        "in_stock": True
    },
    {
        "id": 14,
        "title": "Nintendo Switch OLED",
        "category": "Gaming",
        "price": 350,
        "quantity": 14,
        "rating": 4.7,
        "in_stock": True
    },
    {
        "id": 15,
        "title": "Logitech MX Master 3S",
        "category": "Accessories",
        "price": 120,
        "quantity": 30,
        "rating": 4.8,
        "in_stock": True
    },
    {
        "id": 16,
        "title": "Mechanical Gaming Keyboard",
        "category": "Accessories",
        "price": 150,
        "quantity": 22,
        "rating": 4.5,
        "in_stock": True
    },
    {
        "id": 17,
        "title": "Samsung Portable SSD",
        "category": "Storage",
        "price": 200,
        "quantity": 17,
        "rating": 4.7,
        "in_stock": True
    },
    {
        "id": 18,
        "title": "SanDisk 1TB Flash Drive",
        "category": "Storage",
        "price": 80,
        "quantity": 35,
        "rating": 4.3,
        "in_stock": True
    },
    {
        "id": 19,
        "title": "Canon EOS R50",
        "category": "Camera",
        "price": 950,
        "quantity": 4,
        "rating": 4.8,
        "in_stock": True
    },
    {
        "id": 20,
        "title": "GoPro Hero 13",
        "category": "Camera",
        "price": 500,
        "quantity": 0,
        "rating": 4.6,
        "in_stock": False
    }
]



def search_products(products, keyword):
    results = []

    for product in products:
        if keyword.lower() in product.get("title").lower():
            results.append(product)

    return results

def filter_by_category(products, category):
    results = []

    for product in products:
        if product.get("category").lower() == category.lower():
            results.append(product)

    return results

def filter_by_price_band(products, min_price, max_price):
    results = []

    for product in products:
        if min_price <= product["price"] <= max_price:
            results.append(product)

    return results

