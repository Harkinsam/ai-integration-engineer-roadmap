"""Product Pydantic schemas for API validation and serialization."""


from pydantic import BaseModel, ConfigDict, Field


class ProductBase(BaseModel):
    """Base product fields shared across create/read/update."""

    title: str = Field(..., min_length=1, max_length=255, description="Product title")
    category: str = Field(..., min_length=1, max_length=100, description="Product category")
    price: float = Field(..., gt=0, description="Price in dollars")
    quantity: int = Field(default=0, ge=0, description="Stock quantity")
    rating: float = Field(default=0.0, ge=0, le=5, description="Rating 0-5")
    in_stock: bool = Field(default=True, description="Availability status")


class ProductCreate(ProductBase):
    """Schema for creating a new product (POST /products)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "iPhone 15",
                "category": "Phones",
                "price": 1200.00,
                "quantity": 15,
                "rating": 4.8,
                "in_stock": True,
            }
        }
    )


class ProductUpdate(BaseModel):
    """Schema for updating a product (PUT /products/{id}). All fields optional."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, gt=0)
    quantity: int | None = Field(default=None, ge=0)
    rating: float | None = Field(default=None, ge=0, le=5)
    in_stock: bool | None = Field(default=None)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "price": 1199.99,
                "quantity": 10,
            }
        }
    )


class ProductRead(ProductBase):
    """Schema for reading a product (GET /products, GET /products/{id})."""

    id: int
    created_at: str | None = Field(default=None, alias="created_at_str")
    updated_at: str | None = Field(default=None, alias="updated_at_str")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ProductListResponse(BaseModel):
    """Paginated product list response."""

    items: list[ProductRead]
    total: int
    page: int
    page_size: int
    total_pages: int

    @classmethod
    def create(
        cls, items: list[ProductRead], total: int, page: int, page_size: int
    ) -> "ProductListResponse":
        total_pages = (total + page_size - 1) // page_size
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )