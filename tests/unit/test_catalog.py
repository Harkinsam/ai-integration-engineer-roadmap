from mentorship_lab.schemas.common import PaginationParams, ProductFilters
from mentorship_lab.services import ProductService


async def test_search_products(test_session, seed_products):
    service = ProductService(test_session)
    pagination = PaginationParams(page=1, page_size=20)
    result = await service.search("iphone", pagination)
    assert len(result.items) == 1
    assert result.items[0].title == "iPhone 15"


async def test_search_returns_empty_list(test_session, seed_products):
    service = ProductService(test_session)
    pagination = PaginationParams(page=1, page_size=20)
    result = await service.search("nonexistent", pagination)
    assert result.items == []


async def test_filter_by_category(test_session, seed_products):
    service = ProductService(test_session)
    pagination = PaginationParams(page=1, page_size=20)
    filters = ProductFilters(category="Phones")
    result = await service.get_all(pagination, filters)
    assert len(result.items) == 2
    assert all(p.category == "Phones" for p in result.items)


async def test_filter_by_price_band(test_session, seed_products):
    service = ProductService(test_session)
    pagination = PaginationParams(page=1, page_size=20)
    filters = ProductFilters(min_price=1000, max_price=1500)
    result = await service.get_all(pagination, filters)
    assert len(result.items) == 2


async def test_get_product_by_id(test_session, seed_products):
    service = ProductService(test_session)
    product_id = seed_products[0].id
    result = await service.get_by_id(product_id)
    assert result is not None
    assert result.title == "iPhone 15"


async def test_get_all_products(test_session, seed_products):
    service = ProductService(test_session)
    pagination = PaginationParams(page=1, page_size=20)
    filters = ProductFilters()
    result = await service.get_all(pagination, filters)
    assert len(result.items) == 3


async def test_get_categories(test_session, seed_products):
    service = ProductService(test_session)
    result = await service.get_categories()
    assert "Phones" in result
    assert "Laptops" in result
    assert len(result) == 2