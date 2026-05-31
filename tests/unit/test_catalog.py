from mentorship_lab.catalog import (
    filter_by_category,
    search_products,
)


def test_search_products():
    products = [
        {
            "id": 1,
            "title": "iPhone 15",
            "category": "Phones",
            "price": 1200
        }
    ]

    result = search_products(products, "iphone")

    assert len(result) == 1


def test_search_returns_empty_list():
    products = [
        {
            "id": 1,
            "title": "iPhone 15",
            "category": "Phones",
            "price": 1200
        }
    ]

    result = search_products(products, "laptop")

    assert result == []


def test_filter_by_category():
    products = [
        {
            "id": 1,
            "title": "iPhone 15",
            "category": "Phones",
            "price": 1200
        },
        {
            "id": 2,
            "title": "Dell XPS",
            "category": "Laptops",
            "price": 1800
        }
    ]

    result = filter_by_category(products, "Phones")

    assert len(result) == 1