"""Common schemas for pagination, filtering, and sorting."""


from pydantic import BaseModel, ConfigDict, Field


class PaginationParams(BaseModel):
    """Query parameters for pagination."""

    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


class ProductFilters(BaseModel):
    """Query parameters for product filtering."""

    search: str | None = Field(default=None, description="Search in title/category")
    category: str | None = Field(default=None, description="Filter by category")
    min_price: float | None = Field(default=None, ge=0, description="Minimum price")
    max_price: float | None = Field(default=None, ge=0, description="Maximum price")
    in_stock_only: bool = Field(default=False, description="Only in-stock products")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "search": "iphone",
                "category": "Phones",
                "min_price": 500,
                "max_price": 1500,
                "in_stock_only": True,
            }
        }
    )

    def to_repo_kwargs(self) -> dict:
        """Convert filters to repository method keyword arguments."""
        kwargs = {}
        if self.category:
            kwargs["category"] = self.category
        if self.min_price is not None:
            kwargs["min_price"] = int(self.min_price)
        if self.max_price is not None:
            kwargs["max_price"] = int(self.max_price)
        if self.in_stock_only:
            kwargs["in_stock_only"] = True
        return kwargs


class SortParams(BaseModel):
    """Query parameters for sorting."""

    sort_by: str = Field(default="id", description="Field to sort by")
    sort_order: str = Field(default="asc", pattern="^(asc|desc)$", description="Sort order")

    @property
    def order_desc(self) -> bool:
        return self.sort_order == "desc"