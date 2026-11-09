"""Incremental lab package for the AI system integration engineer track."""

from mentorship_lab.database import close_db, get_db, init_db, lifespan_db
from mentorship_lab.models import Product
from mentorship_lab.repositories import ProductRepository
from mentorship_lab.services import CartService, ProductService

__version__ = "0.1.0"
__all__ = [
    "get_db",
    "init_db",
    "close_db",
    "lifespan_db",
    "Product",
    "ProductRepository",
    "ProductService",
    "CartService",
]
