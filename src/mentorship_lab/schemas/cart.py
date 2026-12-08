"""Cart Pydantic schemas for API validation and serialization."""


from pydantic import BaseModel, ConfigDict, Field


class CartItemBase(BaseModel):
    """Base cart item fields."""

    product_id: int = Field(..., description="Product ID")
    quantity: int = Field(..., ge=1, description="Quantity")


class CartItemCreate(CartItemBase):
    """Schema for creating a cart item."""

    pass


class CartItemUpdate(BaseModel):
    """Schema for updating a cart item."""

    quantity: int = Field(..., ge=0, description="New quantity (0 to remove)")


class CartItemRead(BaseModel):
    """Schema for reading a cart item."""

    id: int
    product_id: int
    quantity: int
    price: int
    product_title: str | None = None
    subtotal: int

    model_config = ConfigDict(from_attributes=True)


class CartBase(BaseModel):
    """Base cart fields."""

    user_id: str = Field(..., min_length=1, max_length=100)


class CartCreate(CartBase):
    """Schema for creating a cart."""

    pass


class CartRead(CartBase):
    """Schema for reading a cart."""

    id: int
    is_active: bool
    items: list[CartItemRead] = []
    total: int = 0
    created_at: str | None = None
    updated_at: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CartSummary(BaseModel):
    """Cart summary with totals."""

    cart_id: int
    user_id: str
    total: int
    item_count: int
    items: list[CartItemRead]